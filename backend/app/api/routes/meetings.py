from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.integrations.providers import CalendarAdapter
from app.models.entities import Company, Contact, Conversation, Lead, Meeting, User
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/meetings", tags=["Stage 7: Meetings"])


class MeetingCreateRequest(BaseModel):
    lead_id: str
    title: str = Field(min_length=3, max_length=255)
    scheduled_start: datetime
    duration_minutes: int = Field(default=30, ge=15, le=180)
    timezone_name: str = Field(default="UTC")
    calendar_provider: str = Field(default="google_calendar")
    notes: Optional[str] = None
    simulate_provider_confirmation: bool = False


class MeetingConfirmRequest(BaseModel):
    provider_event_id: Optional[str] = None
    meeting_link: Optional[str] = None


def _serialize(m: Meeting, company_name: Optional[str] = None, contact_name: Optional[str] = None, contact_email: Optional[str] = None) -> dict:
    return {
        "id": m.id,
        "campaign_id": m.campaign_id,
        "lead_id": m.lead_id,
        "company_id": m.company_id,
        "company_name": company_name,
        "contact_id": m.contact_id,
        "contact_name": contact_name,
        "contact_email": contact_email,
        "title": m.title,
        "scheduled_start": m.scheduled_start.isoformat(),
        "scheduled_end": m.scheduled_end.isoformat(),
        "timezone_name": m.timezone_name,
        "calendar_provider": m.calendar_provider,
        "provider_event_id": m.provider_event_id,
        "meeting_link": m.meeting_link,
        "status": m.status,
        "provider_confirmed": m.provider_confirmed,
        "notes": m.notes,
        "created_at": m.created_at.isoformat(),
    }


@router.get("/availability")
def get_availability(
    days_ahead: int = 5,
    current_user: User = Depends(require_permission("meetings:read")),
):
    adapter = CalendarAdapter()
    return {"slots": adapter.get_available_slots(days_ahead=days_ahead)}


@router.get("")
def list_meetings(
    campaign_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("meetings:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Meeting).filter(Meeting.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(Meeting.campaign_id == campaign_id)
    meetings = q.order_by(Meeting.scheduled_start.asc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()}
    cont_map = {c.id: c for c in db.query(Contact).filter(Contact.workspace_id == current_user.workspace_id).all()}
    return {
        "total": len(meetings),
        "items": [
            _serialize(
                m,
                comp_map.get(m.company_id),
                cont_map[m.contact_id].full_name if m.contact_id in cont_map else None,
                cont_map[m.contact_id].email if m.contact_id in cont_map else None,
            )
            for m in meetings
        ],
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def schedule_meeting(
    payload: MeetingCreateRequest,
    current_user: User = Depends(require_permission("meetings:write")),
    db: Session = Depends(get_db),
):
    lead = (
        db.query(Lead)
        .filter(Lead.id == payload.lead_id, Lead.workspace_id == current_user.workspace_id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    company = db.query(Company).filter(Company.id == lead.company_id).first()
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first()

    start_dt = payload.scheduled_start
    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=timezone.utc)
    end_dt = start_dt + timedelta(minutes=payload.duration_minutes)

    adapter = CalendarAdapter()
    cal_res = adapter.book_meeting(
        provider=payload.calendar_provider,
        title=payload.title,
        start=start_dt,
        end=end_dt,
        attendee_email=contact.email if contact and contact.email else "attendee@example.com",
        simulate_provider_confirmation=payload.simulate_provider_confirmation,
    )

    meeting = Meeting(
        workspace_id=current_user.workspace_id,
        campaign_id=lead.campaign_id,
        lead_id=lead.id,
        company_id=lead.company_id,
        contact_id=lead.contact_id,
        title=payload.title,
        scheduled_start=start_dt,
        scheduled_end=end_dt,
        timezone_name=payload.timezone_name,
        calendar_provider=cal_res.provider,
        provider_event_id=cal_res.data.get("provider_event_id"),
        meeting_link=cal_res.data.get("meeting_link"),
        status=cal_res.data.get("status", "pending_confirmation"),
        provider_confirmed=bool(cal_res.data.get("provider_confirmed", False)),
        notes=payload.notes,
    )
    db.add(meeting)
    if meeting.provider_confirmed:
        lead.status = "meeting_booked"
        db.query(Conversation).filter(Conversation.lead_id == lead.id).update({"status": "booked"})
    db.commit()
    db.refresh(meeting)

    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="meetings.schedule",
        resource_type="meeting",
        resource_id=meeting.id,
        details={"status": meeting.status, "provider_confirmed": meeting.provider_confirmed},
    )
    return _serialize(
        meeting,
        company.name if company else None,
        contact.full_name if contact else None,
        contact.email if contact else None,
    )


@router.post("/{meeting_id}/confirm")
def confirm_meeting(
    meeting_id: str,
    payload: MeetingConfirmRequest,
    current_user: User = Depends(require_permission("meetings:write")),
    db: Session = Depends(get_db),
):
    """Marks a meeting confirmed after receiving confirmation from the calendar provider."""
    meeting = (
        db.query(Meeting)
        .filter(Meeting.id == meeting_id, Meeting.workspace_id == current_user.workspace_id)
        .first()
    )
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")

    meeting.provider_confirmed = True
    meeting.status = "confirmed"
    if payload.provider_event_id:
        meeting.provider_event_id = payload.provider_event_id
    if payload.meeting_link:
        meeting.meeting_link = payload.meeting_link

    lead = db.query(Lead).filter(Lead.id == meeting.lead_id).first()
    if lead:
        lead.status = "meeting_booked"
    db.query(Conversation).filter(Conversation.lead_id == meeting.lead_id).update({"status": "booked"})
    db.commit()
    db.refresh(meeting)

    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="meetings.confirm",
        resource_type="meeting",
        resource_id=meeting.id,
        details={"provider_event_id": meeting.provider_event_id},
    )
    return _serialize(meeting)

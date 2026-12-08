from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.agents.stage7_booking import BookingHandoffAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.integrations.providers import CRMAdapter
from app.models.entities import (
    Campaign,
    Company,
    CompanyAudit,
    Contact,
    Conversation,
    Lead,
    Meeting,
    SalesHandoff,
    User,
)
from app.orchestrator.engine import WorkflowOrchestrator
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/handoffs", tags=["Stage 7: Sales Handoff & CRM"])


class HandoffGenerateRequest(BaseModel):
    lead_id: str
    meeting_id: Optional[str] = None
    assigned_sales_rep: Optional[str] = None
    crm_provider: str = "hubspot"


def _serialize(h: SalesHandoff, company_name: Optional[str] = None) -> dict:
    return {
        "id": h.id,
        "campaign_id": h.campaign_id,
        "meeting_id": h.meeting_id,
        "lead_id": h.lead_id,
        "company_id": h.company_id,
        "company_name": company_name,
        "assigned_sales_rep": h.assigned_sales_rep,
        "executive_briefing": h.executive_briefing,
        "prospect_summary": h.prospect_summary,
        "conversation_summary": h.conversation_summary,
        "recommended_talking_points": h.recommended_talking_points,
        "crm_provider": h.crm_provider,
        "crm_sync_status": h.crm_sync_status,
        "crm_record_id": h.crm_record_id,
        "handoff_status": h.handoff_status,
        "created_at": h.created_at.isoformat(),
    }


@router.get("")
def list_handoffs(
    campaign_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("handoffs:read")),
    db: Session = Depends(get_db),
):
    q = db.query(SalesHandoff).filter(SalesHandoff.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(SalesHandoff.campaign_id == campaign_id)
    items = q.order_by(SalesHandoff.created_at.desc()).all()
    comp_map = {c.id: c.name for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()}
    return {"total": len(items), "items": [_serialize(h, comp_map.get(h.company_id)) for h in items]}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_handoff(
    payload: HandoffGenerateRequest,
    current_user: User = Depends(require_permission("handoffs:write")),
    db: Session = Depends(get_db),
):
    lead = (
        db.query(Lead)
        .filter(Lead.id == payload.lead_id, Lead.workspace_id == current_user.workspace_id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    campaign = db.query(Campaign).filter(Campaign.id == lead.campaign_id).first()
    company = db.query(Company).filter(Company.id == lead.company_id).first()
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first()
    audit = (
        db.query(CompanyAudit)
        .filter(CompanyAudit.company_id == lead.company_id)
        .order_by(CompanyAudit.created_at.desc())
        .first()
    )
    conv = db.query(Conversation).filter(Conversation.lead_id == lead.id).first()
    meeting = db.query(Meeting).filter(Meeting.id == payload.meeting_id).first() if payload.meeting_id else None

    orchestrator = WorkflowOrchestrator(db)
    agent = BookingHandoffAgent()
    run = orchestrator.execute_stage(
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        stage_number=7,
        agent_name=agent.name,
        input_payload={
            "company": {
                "name": company.name if company else "Prospect",
                "website_url": company.website_url if company else None,
                "industry": company.industry if company else None,
            },
            "contact": {
                "full_name": contact.full_name if contact else "Decision Maker",
                "job_title": contact.job_title if contact else None,
                "email": contact.email if contact else None,
            },
            "lead": {"score": lead.score, "qualification_rationale": lead.qualification_rationale},
            "audit": (
                {"recommended_service": audit.recommended_service, "challenges": audit.challenges}
                if audit
                else {}
            ),
            "messages": [{"direction": m.direction, "body": m.body} for m in conv.messages] if conv else [],
            "meeting": {"status": meeting.status} if meeting else {},
        },
        executor_fn=agent.run,
        campaign=campaign,
    )

    out = run.output_payload
    handoff = SalesHandoff(
        workspace_id=current_user.workspace_id,
        campaign_id=lead.campaign_id,
        meeting_id=meeting.id if meeting else None,
        lead_id=lead.id,
        company_id=lead.company_id,
        assigned_sales_rep=payload.assigned_sales_rep or current_user.full_name,
        executive_briefing=out["executive_briefing"],
        prospect_summary=out.get("prospect_summary", {}),
        conversation_summary=out.get("conversation_summary", ""),
        recommended_talking_points=out.get("recommended_talking_points", []),
        crm_provider=payload.crm_provider,
        crm_sync_status="not_synced",
        handoff_status="ready",
    )
    db.add(handoff)
    lead.status = "handoff"
    db.commit()
    db.refresh(handoff)
    return {"agent_run_id": run.id, "handoff": _serialize(handoff, company.name if company else None)}


@router.post("/{handoff_id}/sync-crm")
def sync_handoff_to_crm(
    handoff_id: str,
    current_user: User = Depends(require_permission("handoffs:write")),
    db: Session = Depends(get_db),
):
    handoff = (
        db.query(SalesHandoff)
        .filter(SalesHandoff.id == handoff_id, SalesHandoff.workspace_id == current_user.workspace_id)
        .first()
    )
    if not handoff:
        raise HTTPException(status_code=404, detail="Sales handoff not found.")
    company = db.query(Company).filter(Company.id == handoff.company_id).first()

    adapter = CRMAdapter()
    res = adapter.sync_handoff(
        provider=handoff.crm_provider,
        payload={
            "title": f"M.A.R.C.8 Opportunity — {company.name if company else handoff.company_id}",
            "briefing": handoff.executive_briefing,
        },
    )
    handoff.crm_sync_status = res.data.get("crm_sync_status", "failed")
    handoff.crm_record_id = res.data.get("crm_record_id")
    if res.success:
        handoff.handoff_status = "handed_off"
    db.commit()
    db.refresh(handoff)

    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="handoffs.sync_crm",
        resource_type="sales_handoff",
        resource_id=handoff.id,
        details={"provider": handoff.crm_provider, "crm_sync_status": handoff.crm_sync_status},
    )
    return _serialize(handoff, company.name if company else None)

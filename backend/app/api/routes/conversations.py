from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.agents.stage6_conversation import ConversationIntelligenceAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import (
    Campaign,
    Company,
    Contact,
    Conversation,
    Lead,
    Message,
    SuppressionEntry,
    User,
)
from app.orchestrator.engine import WorkflowOrchestrator

router = APIRouter(prefix="/api/conversations", tags=["Stage 6: Conversation Intelligence"])


class InboundReplyRequest(BaseModel):
    lead_id: str
    campaign_id: Optional[str] = None
    sender_email: Optional[str] = None
    subject: Optional[str] = None
    body: str = Field(min_length=2)


class FollowUpReplyRequest(BaseModel):
    body: str = Field(min_length=2)
    subject: Optional[str] = None


def _serialize(conv: Conversation, company_name: Optional[str] = None, contact_name: Optional[str] = None, contact_email: Optional[str] = None) -> dict:
    return {
        "id": conv.id,
        "campaign_id": conv.campaign_id,
        "lead_id": conv.lead_id,
        "company_name": company_name,
        "contact_name": contact_name,
        "contact_email": contact_email,
        "channel": conv.channel,
        "status": conv.status,
        "classification": conv.classification,
        "detected_objections": conv.detected_objections,
        "recommended_next_action": conv.recommended_next_action,
        "last_message_at": conv.last_message_at.isoformat(),
        "messages": [
            {
                "id": m.id,
                "direction": m.direction,
                "sender": m.sender,
                "recipient": m.recipient,
                "subject": m.subject,
                "body": m.body,
                "classification": m.classification,
                "sent_at": m.sent_at.isoformat(),
            }
            for m in conv.messages
        ],
    }


@router.get("")
def list_conversations(
    campaign_id: Optional[str] = Query(default=None),
    classification: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("conversations:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Conversation).filter(Conversation.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(Conversation.campaign_id == campaign_id)
    if classification:
        q = q.filter(Conversation.classification == classification)
    convs = q.order_by(Conversation.last_message_at.desc()).all()

    lead_map = {l.id: l for l in db.query(Lead).filter(Lead.workspace_id == current_user.workspace_id).all()}
    comp_map = {c.id: c.name for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()}
    cont_map = {c.id: c for c in db.query(Contact).filter(Contact.workspace_id == current_user.workspace_id).all()}

    items = []
    for conv in convs:
        lead = lead_map.get(conv.lead_id)
        comp_name = comp_map.get(lead.company_id) if lead else None
        cont = cont_map.get(lead.contact_id) if lead else None
        items.append(_serialize(conv, comp_name, cont.full_name if cont else None, cont.email if cont else None))
    return {"total": len(items), "items": items}


@router.post("/ingest-reply", status_code=status.HTTP_201_CREATED)
def ingest_inbound_reply(
    payload: InboundReplyRequest,
    current_user: User = Depends(require_permission("conversations:write")),
    db: Session = Depends(get_db),
):
    lead = (
        db.query(Lead)
        .filter(Lead.id == payload.lead_id, Lead.workspace_id == current_user.workspace_id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    campaign = db.query(Campaign).filter(Campaign.id == (payload.campaign_id or lead.campaign_id)).first()
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first()
    company = db.query(Company).filter(Company.id == lead.company_id).first()

    conv = (
        db.query(Conversation)
        .filter(
            Conversation.workspace_id == current_user.workspace_id,
            Conversation.lead_id == lead.id,
            Conversation.campaign_id == lead.campaign_id,
        )
        .first()
    )
    if not conv:
        conv = Conversation(
            workspace_id=current_user.workspace_id,
            campaign_id=lead.campaign_id,
            lead_id=lead.id,
            channel="email",
            status="open",
        )
        db.add(conv)
        db.flush()

    orchestrator = WorkflowOrchestrator(db)
    agent = ConversationIntelligenceAgent()
    run = orchestrator.execute_stage(
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        stage_number=6,
        agent_name=agent.name,
        input_payload={"lead_id": lead.id, "reply_text": payload.body},
        executor_fn=agent.run,
        campaign=campaign,
    )

    out = run.output_payload
    conv.classification = out["classification"]
    conv.status = out["conversation_status"]
    conv.detected_objections = out.get("detected_objections", [])
    conv.recommended_next_action = out.get("recommended_next_action")
    conv.last_message_at = datetime.now(timezone.utc)
    lead.status = out["recommended_lead_status"]

    if out.get("should_suppress") and contact and contact.email:
        contact.is_suppressed = True
        exists = (
            db.query(SuppressionEntry)
            .filter(
                SuppressionEntry.workspace_id == current_user.workspace_id,
                SuppressionEntry.email == contact.email.lower(),
            )
            .first()
        )
        if not exists:
            db.add(
                SuppressionEntry(
                    workspace_id=current_user.workspace_id,
                    email=contact.email.lower(),
                    reason="inbound_opt_out",
                    added_by=current_user.id,
                )
            )

    db.add(
        Message(
            conversation_id=conv.id,
            direction="inbound",
            sender=payload.sender_email or (contact.email if contact else "prospect@unknown"),
            recipient=current_user.email,
            subject=payload.subject or "Re: Outreach",
            body=payload.body,
            classification=out["classification"],
        )
    )
    db.commit()
    db.refresh(conv)
    return {
        "agent_run_id": run.id,
        "conversation": _serialize(
            conv,
            company.name if company else None,
            contact.full_name if contact else None,
            contact.email if contact else None,
        ),
    }


@router.post("/{conversation_id}/reply", status_code=status.HTTP_201_CREATED)
def send_follow_up(
    conversation_id: str,
    payload: FollowUpReplyRequest,
    current_user: User = Depends(require_permission("conversations:write")),
    db: Session = Depends(get_db),
):
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.workspace_id == current_user.workspace_id)
        .first()
    )
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    lead = db.query(Lead).filter(Lead.id == conv.lead_id).first()
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first() if lead else None
    if contact and contact.is_suppressed:
        raise HTTPException(status_code=403, detail="Cannot reply: contact is suppressed/opted-out.")

    db.add(
        Message(
            conversation_id=conv.id,
            direction="outbound",
            sender=current_user.email,
            recipient=contact.email if contact and contact.email else "prospect@unknown",
            subject=payload.subject or "Re: Follow-up",
            body=payload.body,
        )
    )
    conv.last_message_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(conv)
    return _serialize(conv, contact_name=contact.full_name if contact else None, contact_email=contact.email if contact else None)

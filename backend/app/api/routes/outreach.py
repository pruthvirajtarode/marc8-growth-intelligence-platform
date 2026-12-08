from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.agents.stage5_outreach import CopywritingAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.integrations.providers import EmailDeliveryAdapter
from app.models.entities import (
    ApprovalRecord,
    Campaign,
    Company,
    CompanyAudit,
    Contact,
    Conversation,
    Lead,
    Message,
    OutreachAsset,
    User,
)
from app.orchestrator.engine import WorkflowOrchestrator, WorkflowPausedError
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/outreach", tags=["Stage 5: Outreach & Human Approval"])


class OutreachGenerateRequest(BaseModel):
    lead_id: str
    channel: str = Field(default="email")
    idempotency_key: Optional[str] = None


class OutreachEditRequest(BaseModel):
    subject: Optional[str] = Field(default=None, min_length=2, max_length=500)
    body: Optional[str] = Field(default=None, min_length=10)
    follow_up_sequence: Optional[List[Dict[str, Any]]] = None


class ApprovalDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    notes: Optional[str] = None


def _serialize(a: OutreachAsset, company_name: Optional[str] = None, contact_name: Optional[str] = None, contact_email: Optional[str] = None) -> dict:
    return {
        "id": a.id,
        "campaign_id": a.campaign_id,
        "lead_id": a.lead_id,
        "company_name": company_name,
        "contact_name": contact_name,
        "contact_email": contact_email,
        "channel": a.channel,
        "matched_service": a.matched_service,
        "subject": a.subject,
        "body": a.body,
        "mini_audit_summary": a.mini_audit_summary,
        "follow_up_sequence": a.follow_up_sequence,
        "approval_status": a.approval_status,
        "delivery_status": a.delivery_status,
        "approved_by": a.approved_by,
        "approved_at": a.approved_at.isoformat() if a.approved_at else None,
        "sent_at": a.sent_at.isoformat() if a.sent_at else None,
        "provider_message_id": a.provider_message_id,
        "created_at": a.created_at.isoformat(),
    }


@router.get("")
def list_outreach(
    campaign_id: Optional[str] = Query(default=None),
    approval_status: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("outreach:read")),
    db: Session = Depends(get_db),
):
    q = db.query(OutreachAsset).filter(OutreachAsset.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(OutreachAsset.campaign_id == campaign_id)
    if approval_status:
        q = q.filter(OutreachAsset.approval_status == approval_status)
    assets = q.order_by(OutreachAsset.created_at.desc()).all()

    lead_map = {l.id: l for l in db.query(Lead).filter(Lead.workspace_id == current_user.workspace_id).all()}
    comp_map = {c.id: c.name for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()}
    cont_map = {c.id: c for c in db.query(Contact).filter(Contact.workspace_id == current_user.workspace_id).all()}

    items = []
    for a in assets:
        lead = lead_map.get(a.lead_id)
        comp_name = comp_map.get(lead.company_id) if lead else None
        cont = cont_map.get(lead.contact_id) if lead else None
        items.append(_serialize(a, comp_name, cont.full_name if cont else None, cont.email if cont else None))
    return {"total": len(items), "items": items}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_outreach(
    payload: OutreachGenerateRequest,
    current_user: User = Depends(require_permission("outreach:write")),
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

    orchestrator = WorkflowOrchestrator(db)
    agent = CopywritingAgent()
    try:
        run = orchestrator.execute_stage(
            workspace_id=current_user.workspace_id,
            user_id=current_user.id,
            stage_number=5,
            agent_name="Stage5_OfferAndCopywriting",
            input_payload={
                "lead_id": lead.id,
                "company_name": company.name if company else "Prospect",
                "contact_name": contact.full_name if contact else "Decision Maker",
                "contact_title": contact.job_title if contact else "Leader",
                "target_service": campaign.target_service if campaign else "B2B Growth Strategy",
                "channel": payload.channel,
                "audit": (
                    {
                        "recommended_service": audit.recommended_service,
                        "challenges": audit.challenges,
                    }
                    if audit
                    else None
                ),
            },
            executor_fn=agent.run,
            campaign=campaign,
            idempotency_key=payload.idempotency_key,
        )
    except WorkflowPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    out = run.output_payload
    asset = OutreachAsset(
        workspace_id=current_user.workspace_id,
        campaign_id=lead.campaign_id,
        lead_id=lead.id,
        channel=out.get("channel", "email"),
        matched_service=out.get("matched_service", "B2B Growth Strategy"),
        subject=out["subject"],
        body=out["body"],
        mini_audit_summary=out.get("mini_audit_summary"),
        follow_up_sequence=out.get("follow_up_sequence", []),
        approval_status="pending_approval",
        delivery_status="not_sent",
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {
        "agent_run_id": run.id,
        "status": run.status,
        "asset": _serialize(asset, company.name if company else None, contact.full_name if contact else None, contact.email if contact else None),
    }


@router.patch("/{asset_id}")
def edit_outreach(
    asset_id: str,
    payload: OutreachEditRequest,
    current_user: User = Depends(require_permission("outreach:write")),
    db: Session = Depends(get_db),
):
    asset = (
        db.query(OutreachAsset)
        .filter(OutreachAsset.id == asset_id, OutreachAsset.workspace_id == current_user.workspace_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Outreach asset not found.")
    if asset.delivery_status in ("sent_sandbox", "sent_live"):
        raise HTTPException(status_code=409, detail="Cannot edit outreach that has already been sent.")
    if payload.subject is not None:
        asset.subject = payload.subject
    if payload.body is not None:
        asset.body = payload.body
    if payload.follow_up_sequence is not None:
        asset.follow_up_sequence = payload.follow_up_sequence
    # Any edit resets approval to pending_approval
    asset.approval_status = "pending_approval"
    db.commit()
    db.refresh(asset)
    return _serialize(asset)


@router.post("/{asset_id}/approval")
def decide_approval(
    asset_id: str,
    payload: ApprovalDecisionRequest,
    current_user: User = Depends(require_permission("outreach:approve")),
    db: Session = Depends(get_db),
):
    asset = (
        db.query(OutreachAsset)
        .filter(OutreachAsset.id == asset_id, OutreachAsset.workspace_id == current_user.workspace_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Outreach asset not found.")

    asset.approval_status = payload.decision
    asset.approved_by = current_user.id
    asset.approved_at = datetime.now(timezone.utc)

    db.add(
        ApprovalRecord(
            workspace_id=current_user.workspace_id,
            entity_type="outreach_asset",
            entity_id=asset.id,
            decision=payload.decision,
            reviewer_id=current_user.id,
            notes=payload.notes,
        )
    )
    db.commit()
    db.refresh(asset)

    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action=f"outreach.{payload.decision}",
        resource_type="outreach_asset",
        resource_id=asset.id,
        details={"notes": payload.notes},
    )
    return _serialize(asset)


@router.post("/{asset_id}/send")
def send_outreach(
    asset_id: str,
    current_user: User = Depends(require_permission("outreach:send")),
    db: Session = Depends(get_db),
):
    asset = (
        db.query(OutreachAsset)
        .filter(OutreachAsset.id == asset_id, OutreachAsset.workspace_id == current_user.workspace_id)
        .first()
    )
    if not asset:
        raise HTTPException(status_code=404, detail="Outreach asset not found.")

    # Mandatory human approval gate (PRD §4.2 & §8.2)
    if asset.approval_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Outreach cannot be sent without authorized human approval.",
        )
    if asset.delivery_status in ("sent_sandbox", "sent_live"):
        raise HTTPException(status_code=409, detail="Outreach asset has already been sent.")

    lead = db.query(Lead).filter(Lead.id == asset.lead_id).first()
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first() if lead else None
    if not contact or not contact.email:
        raise HTTPException(status_code=400, detail="Lead contact does not have an email address.")
    if contact.is_suppressed:
        asset.delivery_status = "suppressed"
        db.commit()
        raise HTTPException(status_code=403, detail="Contact is on the suppression/opt-out list.")

    adapter = EmailDeliveryAdapter()
    res = adapter.send_email(contact.email, asset.subject, asset.body)
    asset.delivery_status = res.data.get("delivery_status", "failed")
    asset.provider_message_id = res.data.get("message_id")
    if res.success:
        asset.sent_at = datetime.now(timezone.utc)
        if lead and lead.status in ("new", "qualified"):
            lead.status = "contacted"

        # Open or append to chronological Conversation record
        conv = (
            db.query(Conversation)
            .filter(
                Conversation.workspace_id == current_user.workspace_id,
                Conversation.lead_id == asset.lead_id,
                Conversation.campaign_id == asset.campaign_id,
            )
            .first()
        )
        if not conv:
            conv = Conversation(
                workspace_id=current_user.workspace_id,
                campaign_id=asset.campaign_id,
                lead_id=asset.lead_id,
                channel=asset.channel,
                status="open",
                classification="awaiting_reply",
            )
            db.add(conv)
            db.flush()

        db.add(
            Message(
                conversation_id=conv.id,
                outreach_asset_id=asset.id,
                direction="outbound",
                sender=current_user.email,
                recipient=contact.email,
                subject=asset.subject,
                body=asset.body,
            )
        )
        conv.last_message_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(asset)
    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="outreach.send",
        resource_type="outreach_asset",
        resource_id=asset.id,
        details={"delivery_status": asset.delivery_status, "recipient": contact.email},
    )
    return _serialize(asset, contact_name=contact.full_name, contact_email=contact.email)

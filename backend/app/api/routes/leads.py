from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.agents.stage4_leads import LeadDiscoveryAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import (
    Campaign,
    Company,
    CompanyAudit,
    Contact,
    ICPProfile,
    Lead,
    LeadScore,
    SuppressionEntry,
    User,
)
from app.orchestrator.engine import WorkflowOrchestrator, WorkflowPausedError

router = APIRouter(prefix="/api/leads", tags=["Stage 4: Leads & Qualification"])


class LeadDiscoverRequest(BaseModel):
    campaign_id: str
    company_id: str
    idempotency_key: Optional[str] = None


def _serialize_lead(lead: Lead, company: Optional[Company], contact: Optional[Contact]) -> dict:
    return {
        "id": lead.id,
        "campaign_id": lead.campaign_id,
        "company_id": lead.company_id,
        "company_name": company.name if company else None,
        "company_domain": company.domain if company else None,
        "contact_id": lead.contact_id,
        "contact_name": contact.full_name if contact else None,
        "contact_title": contact.job_title if contact else None,
        "contact_email": contact.email if contact else None,
        "is_suppressed": contact.is_suppressed if contact else False,
        "status": lead.status,
        "score": lead.score,
        "icp_match_percentage": lead.icp_match_percentage,
        "qualification_rationale": lead.qualification_rationale,
        "source": lead.source,
        "verification_status": lead.verification_status,
        "created_at": lead.created_at.isoformat(),
    }


@router.get("")
def list_leads(
    campaign_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    min_score: Optional[float] = Query(default=None),
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(require_permission("leads:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Lead).filter(Lead.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(Lead.campaign_id == campaign_id)
    if status_filter:
        q = q.filter(Lead.status == status_filter)
    if min_score is not None:
        q = q.filter(Lead.score >= min_score)
    total = q.count()
    items = q.order_by(Lead.score.desc(), Lead.created_at.desc()).offset(skip).limit(min(limit, 100)).all()

    comp_map = {c.id: c for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()}
    cont_map = {c.id: c for c in db.query(Contact).filter(Contact.workspace_id == current_user.workspace_id).all()}
    return {
        "total": total,
        "items": [_serialize_lead(l, comp_map.get(l.company_id), cont_map.get(l.contact_id)) for l in items],
    }


@router.post("/discover", status_code=status.HTTP_201_CREATED)
def discover_and_qualify_leads(
    payload: LeadDiscoverRequest,
    current_user: User = Depends(require_permission("leads:write")),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == payload.campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    company = (
        db.query(Company)
        .filter(Company.id == payload.company_id, Company.workspace_id == current_user.workspace_id)
        .first()
    )
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    icp = None
    if campaign.selected_icp_id:
        icp = db.query(ICPProfile).filter(ICPProfile.id == campaign.selected_icp_id).first()
    if not icp:
        icp = (
            db.query(ICPProfile)
            .filter(ICPProfile.campaign_id == campaign.id)
            .order_by(ICPProfile.created_at.desc())
            .first()
        )

    latest_audit = (
        db.query(CompanyAudit)
        .filter(CompanyAudit.company_id == company.id)
        .order_by(CompanyAudit.created_at.desc())
        .first()
    )
    existing_contacts = (
        db.query(Contact)
        .filter(Contact.company_id == company.id, Contact.workspace_id == current_user.workspace_id)
        .all()
    )

    orchestrator = WorkflowOrchestrator(db)
    agent = LeadDiscoveryAgent()
    try:
        run = orchestrator.execute_stage(
            workspace_id=current_user.workspace_id,
            user_id=current_user.id,
            stage_number=4,
            agent_name=agent.name,
            input_payload={
                "company": {
                    "id": company.id,
                    "name": company.name,
                    "domain": company.domain,
                    "website_url": company.website_url,
                    "industry": company.industry,
                    "geography": company.geography,
                },
                "icp": (
                    {
                        "industries": icp.industries,
                        "geographies": icp.geographies,
                        "decision_maker_roles": icp.decision_maker_roles,
                    }
                    if icp
                    else None
                ),
                "audit_score": latest_audit.overall_score if latest_audit else None,
                "contacts": [
                    {
                        "id": c.id,
                        "full_name": c.full_name,
                        "job_title": c.job_title,
                        "department": c.department,
                        "email": c.email,
                        "verification_status": c.verification_status,
                        "source_provider": c.source_provider,
                    }
                    for c in existing_contacts
                ],
            },
            executor_fn=agent.run,
            campaign=campaign,
            idempotency_key=payload.idempotency_key,
        )
    except WorkflowPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    created_leads = []
    for item in run.output_payload.get("scored_leads", []):
        c_data = item["contact"]
        s_data = item["scoring"]

        email_norm = c_data.get("email").lower() if c_data.get("email") else None
        contact = None
        if c_data.get("id"):
            contact = db.query(Contact).filter(Contact.id == c_data["id"]).first()
        elif email_norm:
            contact = (
                db.query(Contact)
                .filter(Contact.workspace_id == current_user.workspace_id, Contact.email == email_norm)
                .first()
            )
        if not contact:
            suppressed = bool(
                email_norm
                and db.query(SuppressionEntry)
                .filter(
                    SuppressionEntry.workspace_id == current_user.workspace_id,
                    SuppressionEntry.email == email_norm,
                )
                .first()
            )
            contact = Contact(
                workspace_id=current_user.workspace_id,
                company_id=company.id,
                full_name=c_data["full_name"],
                job_title=c_data.get("job_title"),
                department=c_data.get("department"),
                email=email_norm,
                source_provider=c_data.get("source_provider", "lead_discovery_agent"),
                source_url=c_data.get("source_url", company.website_url),
                verification_status=c_data.get("verification_status", "unverified"),
                is_suppressed=suppressed,
            )
            db.add(contact)
            db.flush()

        # Deduplicate lead per campaign + contact
        lead = (
            db.query(Lead)
            .filter(
                Lead.workspace_id == current_user.workspace_id,
                Lead.campaign_id == campaign.id,
                Lead.contact_id == contact.id,
            )
            .first()
        )
        if not lead:
            lead = Lead(
                workspace_id=current_user.workspace_id,
                campaign_id=campaign.id,
                company_id=company.id,
                contact_id=contact.id,
                status="suppressed" if contact.is_suppressed else s_data["status"],
                score=s_data["total_score"],
                icp_match_percentage=s_data["icp_match_percentage"],
                qualification_rationale=s_data["qualification_rationale"],
                source=contact.source_provider,
                verification_status=contact.verification_status,
            )
            db.add(lead)
            db.flush()
        else:
            lead.score = s_data["total_score"]
            lead.icp_match_percentage = s_data["icp_match_percentage"]
            lead.qualification_rationale = s_data["qualification_rationale"]

        db.add(
            LeadScore(
                lead_id=lead.id,
                icp_fit_score=s_data["icp_fit_score"],
                signal_strength_score=s_data["signal_strength_score"],
                contact_quality_score=s_data["contact_quality_score"],
                total_score=s_data["total_score"],
                breakdown=s_data,
            )
        )
        created_leads.append((lead, contact))

    db.commit()
    return {
        "agent_run_id": run.id,
        "status": run.status,
        "leads": [_serialize_lead(l, company, c) for l, c in created_leads],
    }

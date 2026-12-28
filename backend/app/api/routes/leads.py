from typing import List, Optional
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.agents.stage4_leads import LeadDiscoveryAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.integrations.providers import ContactDataAdapter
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
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/leads", tags=["Stage 4: Leads & Qualification"])


class LeadDiscoverRequest(BaseModel):
    campaign_id: str
    company_id: str
    idempotency_key: Optional[str] = None


def _serialize_lead(
    lead: Lead,
    company: Optional[Company],
    contact: Optional[Contact],
    campaign: Optional[Campaign] = None,
) -> dict:
    return {
        "id": lead.id,
        "campaign_id": lead.campaign_id,
        "campaign_name": campaign.name if campaign else None,
        "company_id": lead.company_id,
        "company_name": company.name if company else None,
        "company_domain": company.domain if company else None,
        "company_website": company.website_url if company else None,
        "contact_id": lead.contact_id,
        "contact_name": contact.full_name if contact else None,
        "contact_title": contact.job_title if contact else None,
        "contact_email": contact.email if contact else None,
        "contact_phone": contact.phone if contact else None,
        "contact_linkedin": contact.linkedin_url if contact else None,
        "source_url": contact.source_url if contact else None,
        "is_suppressed": contact.is_suppressed if contact else False,
        "status": lead.status,
        "score": lead.score,
        "icp_match_percentage": lead.icp_match_percentage,
        "qualification_rationale": lead.qualification_rationale,
        "source": lead.source,
        "verification_status": lead.verification_status,
        "created_at": lead.created_at.isoformat(),
    }


class LeadSheetUpdateRequest(BaseModel):
    contact_name: Optional[str] = None
    contact_title: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_linkedin: Optional[str] = None
    status: Optional[str] = None
    score: Optional[float] = None
    verification_status: Optional[str] = None
    qualification_rationale: Optional[str] = None


class LeadImportRow(BaseModel):
    contact_name: str = Field(min_length=1, max_length=200)
    contact_title: Optional[str] = None
    company_name: str = Field(min_length=1, max_length=200)
    company_website: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_linkedin: Optional[str] = None
    status: Optional[str] = "new"
    notes: Optional[str] = ""


class LeadBulkImportRequest(BaseModel):
    campaign_id: str
    rows: List[LeadImportRow]


@router.get("")
def list_leads(
    campaign_id: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    min_score: Optional[float] = Query(default=None),
    skip: int = 0,
    limit: int = 100,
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
    items = q.order_by(Lead.score.desc(), Lead.created_at.desc()).offset(skip).limit(min(limit, 500)).all()

    comp_map = {c.id: c for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()}
    cont_map = {c.id: c for c in db.query(Contact).filter(Contact.workspace_id == current_user.workspace_id).all()}
    camp_map = {c.id: c for c in db.query(Campaign).filter(Campaign.workspace_id == current_user.workspace_id).all()}
    return {
        "total": total,
        "items": [
            _serialize_lead(l, comp_map.get(l.company_id), cont_map.get(l.contact_id), camp_map.get(l.campaign_id))
            for l in items
        ],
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
        "leads": [_serialize_lead(l, company, c, campaign) for l, c in created_leads],
    }


@router.patch("/{lead_id}")
def update_lead_sheet_row(
    lead_id: str,
    payload: LeadSheetUpdateRequest,
    current_user: User = Depends(require_permission("leads:write")),
    db: Session = Depends(get_db),
):
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.workspace_id == current_user.workspace_id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first()
    company = db.query(Company).filter(Company.id == lead.company_id).first()
    campaign = db.query(Campaign).filter(Campaign.id == lead.campaign_id).first()

    if payload.status is not None:
        lead.status = payload.status.strip().lower()
    if payload.score is not None:
        lead.score = max(0.0, min(100.0, float(payload.score)))
    if payload.verification_status is not None:
        v = payload.verification_status.strip().lower()
        lead.verification_status = v
        if contact:
            contact.verification_status = v
    if payload.qualification_rationale is not None:
        lead.qualification_rationale = payload.qualification_rationale

    if contact:
        if payload.contact_name is not None and payload.contact_name.strip():
            contact.full_name = payload.contact_name.strip()
        if payload.contact_title is not None:
            contact.job_title = payload.contact_title.strip() or None
        if payload.contact_email is not None:
            new_email = payload.contact_email.strip().lower() or None
            if new_email and new_email != contact.email:
                dup = (
                    db.query(Contact)
                    .filter(
                        Contact.workspace_id == current_user.workspace_id,
                        Contact.email == new_email,
                        Contact.id != contact.id,
                    )
                    .first()
                )
                if dup:
                    raise HTTPException(status_code=409, detail="Another contact already uses that email.")
                contact.email = new_email
        if payload.contact_phone is not None:
            contact.phone = payload.contact_phone.strip() or None
        if payload.contact_linkedin is not None:
            contact.linkedin_url = payload.contact_linkedin.strip() or None

    db.commit()
    db.refresh(lead)
    return _serialize_lead(lead, company, contact, campaign)


@router.post("/{lead_id}/verify")
def verify_lead_email(
    lead_id: str,
    current_user: User = Depends(require_permission("leads:write")),
    db: Session = Depends(get_db),
):
    """Live SMTP/MX email verification via Hunter.io Email Verifier API."""
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.workspace_id == current_user.workspace_id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    contact = db.query(Contact).filter(Contact.id == lead.contact_id).first()
    company = db.query(Company).filter(Company.id == lead.company_id).first()
    campaign = db.query(Campaign).filter(Campaign.id == lead.campaign_id).first()

    if not contact or not contact.email:
        raise HTTPException(status_code=400, detail="Lead has no email address to verify.")

    result = ContactDataAdapter().verify_email(contact.email)
    new_status = result.data.get("verification_status", "unverified")
    if result.mode == "live" and result.success:
        contact.verification_status = new_status
        lead.verification_status = new_status
        db.commit()
        db.refresh(lead)

    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="leads.verify_email",
        resource_type="lead",
        resource_id=lead.id,
        details={"email": contact.email, "provider": result.provider, "mode": result.mode, "status": new_status},
    )
    return {
        "lead": _serialize_lead(lead, company, contact, campaign),
        "verification": {
            "provider": result.provider,
            "mode": result.mode,
            "success": result.success,
            "error": result.error,
            **result.data,
        },
    }


@router.delete("/{lead_id}", status_code=status.HTTP_200_OK)
def delete_lead(
    lead_id: str,
    current_user: User = Depends(require_permission("leads:write")),
    db: Session = Depends(get_db),
):
    lead = (
        db.query(Lead)
        .filter(Lead.id == lead_id, Lead.workspace_id == current_user.workspace_id)
        .first()
    )
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found.")
    db.delete(lead)
    db.commit()
    return {"deleted": True, "id": lead_id}


@router.post("/import", status_code=status.HTTP_201_CREATED)
def bulk_import_leads(
    payload: LeadBulkImportRequest,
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

    imported = 0
    ws_id = current_user.workspace_id
    for row in payload.rows[:200]:
        raw_url = (row.company_website or "").strip()
        if raw_url:
            norm_url = raw_url if raw_url.startswith(("http://", "https://")) else f"https://{raw_url}"
            domain = urlparse(norm_url).netloc.lower().replace("www.", "") or raw_url.lower()
        elif row.contact_email and "@" in row.contact_email:
            domain = row.contact_email.strip().lower().split("@")[-1]
            norm_url = f"https://{domain}"
        else:
            slug = "".join(ch for ch in row.company_name.lower() if ch.isalnum())[:20] or "company"
            domain = f"{slug}.local"
            norm_url = f"https://{domain}"

        company = db.query(Company).filter(Company.workspace_id == ws_id, Company.domain == domain).first()
        if not company:
            company = Company(
                workspace_id=ws_id,
                campaign_id=campaign.id,
                name=row.company_name.strip(),
                domain=domain,
                website_url=norm_url,
                source_provider="crm_sheet_import",
                source_url=norm_url,
            )
            db.add(company)
            db.flush()

        email_norm = row.contact_email.strip().lower() if row.contact_email and row.contact_email.strip() else None
        contact = (
            db.query(Contact).filter(Contact.workspace_id == ws_id, Contact.email == email_norm).first()
            if email_norm
            else None
        )
        if not contact:
            contact = Contact(
                workspace_id=ws_id,
                company_id=company.id,
                full_name=row.contact_name.strip(),
                job_title=(row.contact_title or "").strip() or None,
                email=email_norm,
                phone=(row.contact_phone or "").strip() or None,
                linkedin_url=(row.contact_linkedin or "").strip() or None,
                source_provider="crm_sheet_import",
                source_url=norm_url,
                verification_status="unverified",
            )
            db.add(contact)
            db.flush()

        existing_lead = (
            db.query(Lead)
            .filter(Lead.workspace_id == ws_id, Lead.campaign_id == campaign.id, Lead.contact_id == contact.id)
            .first()
        )
        if not existing_lead:
            db.add(
                Lead(
                    workspace_id=ws_id,
                    campaign_id=campaign.id,
                    company_id=company.id,
                    contact_id=contact.id,
                    status=(row.status or "new").strip().lower(),
                    score=60.0,
                    icp_match_percentage=60.0,
                    qualification_rationale=(row.notes or "Imported via CRM Lead Sheet.").strip(),
                    source="crm_sheet_import",
                    verification_status=contact.verification_status,
                )
            )
            imported += 1

    db.commit()
    return {"imported": imported, "total_submitted": len(payload.rows)}

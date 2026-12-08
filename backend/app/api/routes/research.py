from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.agents.stage3_research import OpportunityAnalystAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Campaign, Company, CompanyAudit, ResearchRecord, User
from app.orchestrator.engine import WorkflowOrchestrator, WorkflowPausedError

router = APIRouter(prefix="/api/research", tags=["Stage 3: Company Intelligence & Audits"])


class CompanyResearchRequest(BaseModel):
    company_id: str
    campaign_id: Optional[str] = None
    idempotency_key: Optional[str] = None


def _serialize_audit(a: CompanyAudit, company_name: Optional[str] = None) -> dict:
    return {
        "id": a.id,
        "company_id": a.company_id,
        "company_name": company_name,
        "campaign_id": a.campaign_id,
        "website_findings": a.website_findings,
        "seo_findings": a.seo_findings,
        "competitor_findings": a.competitor_findings,
        "growth_signals": a.growth_signals,
        "challenges": a.challenges,
        "opportunities": a.opportunities,
        "recommended_service": a.recommended_service,
        "executive_summary": a.executive_summary,
        "evidence_links": a.evidence_links,
        "overall_score": a.overall_score,
        "confidence_indicator": a.confidence_indicator,
        "created_at": a.created_at.isoformat(),
    }


@router.get("/audits")
def list_audits(
    company_id: Optional[str] = Query(default=None),
    campaign_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("companies:read")),
    db: Session = Depends(get_db),
):
    q = db.query(CompanyAudit).filter(CompanyAudit.workspace_id == current_user.workspace_id)
    if company_id:
        q = q.filter(CompanyAudit.company_id == company_id)
    if campaign_id:
        q = q.filter(CompanyAudit.campaign_id == campaign_id)
    audits = q.order_by(CompanyAudit.created_at.desc()).all()
    comp_map = {
        c.id: c.name
        for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()
    }
    return {"total": len(audits), "items": [_serialize_audit(a, comp_map.get(a.company_id)) for a in audits]}


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
def run_company_research(
    payload: CompanyResearchRequest,
    current_user: User = Depends(require_permission("companies:write")),
    db: Session = Depends(get_db),
):
    company = (
        db.query(Company)
        .filter(Company.id == payload.company_id, Company.workspace_id == current_user.workspace_id)
        .first()
    )
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    campaign_id = payload.campaign_id or company.campaign_id
    campaign = None
    if campaign_id:
        campaign = (
            db.query(Campaign)
            .filter(Campaign.id == campaign_id, Campaign.workspace_id == current_user.workspace_id)
            .first()
        )

    orchestrator = WorkflowOrchestrator(db)
    agent = OpportunityAnalystAgent()
    try:
        run = orchestrator.execute_stage(
            workspace_id=current_user.workspace_id,
            user_id=current_user.id,
            stage_number=3,
            agent_name="Stage3_ResearchSuite",
            input_payload={
                "company_id": company.id,
                "company_name": company.name,
                "website_url": company.website_url,
                "industry": company.industry,
                "target_service": campaign.target_service if campaign else "B2B Growth & Digital Strategy",
            },
            executor_fn=agent.run,
            campaign=campaign,
            idempotency_key=payload.idempotency_key,
        )
    except WorkflowPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    out = run.output_payload
    raw = out.get("raw_research_record", {})
    record = ResearchRecord(
        workspace_id=current_user.workspace_id,
        company_id=company.id,
        campaign_id=campaign.id if campaign else None,
        agent_name="WebsiteAnalystAgent",
        source_url=raw.get("source_url", company.website_url),
        raw_data=raw.get("raw_data", {}),
        verification_status=raw.get("verification_status", "observed"),
        confidence_score=raw.get("confidence_score", 0.5),
    )
    db.add(record)

    if out.get("detected_technologies"):
        company.technologies = out["detected_technologies"]
    company.verification_status = raw.get("verification_status", company.verification_status)

    audit = CompanyAudit(
        workspace_id=current_user.workspace_id,
        company_id=company.id,
        campaign_id=campaign.id if campaign else None,
        website_findings=out.get("website_findings", {}),
        seo_findings=out.get("seo_findings", {}),
        competitor_findings=out.get("competitor_findings", {}),
        growth_signals=out.get("growth_signals", []),
        challenges=out.get("challenges", []),
        opportunities=out.get("opportunities", []),
        recommended_service=out.get("recommended_service", "B2B Growth Strategy"),
        executive_summary=out.get("executive_summary", ""),
        evidence_links=out.get("evidence_links", []),
        overall_score=out.get("overall_score", 0.0),
        confidence_indicator=out.get("confidence_indicator", "medium"),
    )
    db.add(audit)
    db.commit()
    db.refresh(audit)

    return {
        "agent_run_id": run.id,
        "status": run.status,
        "audit": _serialize_audit(audit, company.name),
    }

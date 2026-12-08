from typing import Any, Dict
from app.agents.stage3_research import OpportunityAnalystAgent
from app.core.database import SessionLocal
from app.models.entities import Campaign, Company, CompanyAudit, ResearchRecord
from app.orchestrator.engine import WorkflowOrchestrator
from app.workers.celery_app import celery_app


@celery_app.task(bind=True, max_retries=3, default_retry_delay=10)
def run_company_research_task(self, workspace_id: str, user_id: str, company_id: str, campaign_id: str | None = None) -> Dict[str, Any]:
    """Idempotent background task for Stage 3 company intelligence research."""
    db = SessionLocal()
    try:
        company = db.query(Company).filter(Company.id == company_id, Company.workspace_id == workspace_id).first()
        if not company:
            return {"status": "not_found", "company_id": company_id}
        campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first() if campaign_id else None
        orchestrator = WorkflowOrchestrator(db)
        agent = OpportunityAnalystAgent()
        run = orchestrator.execute_stage(
            workspace_id=workspace_id,
            user_id=user_id,
            stage_number=3,
            agent_name="Stage3_ResearchSuite",
            input_payload={
                "company_name": company.name,
                "website_url": company.website_url,
                "industry": company.industry,
                "target_service": campaign.target_service if campaign else "B2B Growth Strategy",
            },
            executor_fn=agent.run,
            campaign=campaign,
            idempotency_key=f"celery-research-{company_id}-{self.request.id}",
        )
        if run.status == "completed":
            out = run.output_payload
            raw = out.get("raw_research_record", {})
            db.add(
                ResearchRecord(
                    workspace_id=workspace_id,
                    company_id=company.id,
                    campaign_id=campaign_id,
                    agent_name="WebsiteAnalystAgent",
                    source_url=raw.get("source_url", company.website_url),
                    raw_data=raw.get("raw_data", {}),
                    verification_status=raw.get("verification_status", "observed"),
                    confidence_score=raw.get("confidence_score", 0.5),
                )
            )
            audit = CompanyAudit(
                workspace_id=workspace_id,
                company_id=company.id,
                campaign_id=campaign_id,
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
        return {"status": run.status, "run_id": run.id}
    finally:
        db.close()

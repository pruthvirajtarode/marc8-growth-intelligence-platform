from typing import Optional
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.agents.stage1_market import MarketResearchAgent
from app.agents.stage2_icp import ICPAgent
from app.agents.stage3_research import OpportunityAnalystAgent
from app.agents.stage4_leads import LeadDiscoveryAgent
from app.agents.stage5_outreach import CopywritingAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.integrations.providers import SearchProviderAdapter
from app.models.entities import (
    BuyerPersona,
    Campaign,
    Company,
    CompanyAudit,
    Contact,
    ICPProfile,
    Lead,
    LeadScore,
    Market,
    OutreachAsset,
    ResearchRecord,
    User,
)
from app.orchestrator.engine import WorkflowOrchestrator, WorkflowPausedError
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/campaigns", tags=["Campaigns"])


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: Optional[str] = None
    goal: Optional[str] = None
    target_service: str = Field(default="B2B Growth & Digital Strategy", min_length=2, max_length=255)
    selected_market_id: Optional[str] = None
    selected_icp_id: Optional[str] = None


class CampaignUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=255)
    description: Optional[str] = None
    goal: Optional[str] = None
    target_service: Optional[str] = None
    status: Optional[str] = None
    selected_market_id: Optional[str] = None
    selected_icp_id: Optional[str] = None


def _serialize(c: Campaign) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "goal": c.goal,
        "target_service": c.target_service,
        "status": c.status,
        "current_stage": c.current_stage,
        "workflow_state": c.workflow_state,
        "selected_market_id": c.selected_market_id,
        "selected_icp_id": c.selected_icp_id,
        "owner_id": c.owner_id,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }


@router.get("")
def list_campaigns(
    search: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(require_permission("campaigns:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Campaign).filter(Campaign.workspace_id == current_user.workspace_id)
    if search:
        q = q.filter(Campaign.name.ilike(f"%{search}%"))
    if status_filter:
        q = q.filter(Campaign.status == status_filter)
    total = q.count()
    items = q.order_by(Campaign.created_at.desc()).offset(skip).limit(min(limit, 100)).all()
    return {"total": total, "items": [_serialize(c) for c in items]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CampaignCreate,
    current_user: User = Depends(require_permission("campaigns:write")),
    db: Session = Depends(get_db),
):
    campaign = Campaign(
        workspace_id=current_user.workspace_id,
        owner_id=current_user.id,
        name=payload.name.strip(),
        description=payload.description,
        goal=payload.goal,
        target_service=payload.target_service.strip(),
        selected_market_id=payload.selected_market_id,
        selected_icp_id=payload.selected_icp_id,
        status="draft",
        current_stage=1,
        workflow_state={},
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="campaigns.create",
        resource_type="campaign",
        resource_id=campaign.id,
        details={"name": campaign.name},
    )
    return _serialize(campaign)


@router.get("/{campaign_id}")
def get_campaign(
    campaign_id: str,
    current_user: User = Depends(require_permission("campaigns:read")),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    return _serialize(campaign)


@router.patch("/{campaign_id}")
def update_campaign(
    campaign_id: str,
    payload: CampaignUpdate,
    current_user: User = Depends(require_permission("campaigns:write")),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    for field, val in payload.model_dump(exclude_none=True).items():
        setattr(campaign, field, val)
    db.commit()
    db.refresh(campaign)
    return _serialize(campaign)


@router.post("/{campaign_id}/pause")
def pause_campaign(
    campaign_id: str,
    current_user: User = Depends(require_permission("campaigns:run")),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    orch = WorkflowOrchestrator(db)
    return _serialize(orch.pause_campaign(campaign))


_AGGREGATOR_DOMAINS = {
    "wikipedia.org",
    "linkedin.com",
    "clutch.co",
    "g2.com",
    "crunchbase.com",
    "forbes.com",
    "reddit.com",
    "youtube.com",
    "medium.com",
    "instagram.com",
    "facebook.com",
    "x.com",
    "twitter.com",
    "github.com",
    "glassdoor.com",
    "indeed.com",
    "ambitionbox.com",
    "yelp.com",
    "trustpilot.com",
    "capterra.com",
    "statista.com",
    "gartner.com",
    "mckinsey.com",
    "builtin.com",
    "goodfirms.co",
    "designrush.com",
    "sortlist.com",
    "tracxn.com",
    "zoominfo.com",
    "bloomberg.com",
    "techcrunch.com",
    "inc42.com",
    "yourstory.com",
    "economictimes.indiatimes.com",
    "amazon.com",
    "amazon.in",
    "google.com",
    "bing.com",
    "quora.com",
    "pinterest.com",
    "tiktok.com",
}


def _extract_clean_company_from_results(results: list[dict]) -> tuple[Optional[str], Optional[str]]:
    for r in results:
        url = (r.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        parsed = urlparse(url)
        host = (parsed.netloc or "").lower().replace("www.", "")
        if not host or "." not in host:
            continue
        if any(host == agg or host.endswith(f".{agg}") for agg in _AGGREGATOR_DOMAINS):
            continue
        base_url = f"https://{host}"
        domain_brand = host.split(".")[0].replace("-", " ").replace("_", " ").title()
        raw_title = (r.get("title") or "").split("|")[0].split(" - ")[0].split(":")[0].strip()
        lower_t = raw_title.lower()
        is_article_title = (
            "?" in raw_title
            or len(raw_title.split()) > 4
            or any(
                lower_t.startswith(prefix)
                for prefix in ("what ", "how ", "why ", "top ", "best ", "list ", "guide ", "the ", "10 ", "20 ", "50 ")
            )
        )
        name = domain_brand if (not raw_title or is_article_title) else raw_title[:60]
        return name, base_url
    return None, None


def _discover_target_company(industry: str, geography: str, stage1_sources: list[dict]) -> tuple[str, str, str]:
    """Auto-discover a real prospect company via live Tavily search so Stages 3-5 never stall at Stage 2."""
    search_res = SearchProviderAdapter().search(
        f"top {industry} brand company {geography} official website",
        max_results=6,
    )
    if search_res.mode == "live" and search_res.data.get("results"):
        name, url = _extract_clean_company_from_results(search_res.data["results"])
        if name and url:
            return name, url, "tavily_auto_discovery"

    name, url = _extract_clean_company_from_results(stage1_sources)
    if name and url:
        return name, url, "stage1_market_discovery"

    # Deterministic fallback for offline/sandbox testing so Stages 3-5 still complete cleanly
    slug = "".join(ch for ch in industry.lower() if ch.isalnum())[:18] or "enterprise"
    return f"{industry.strip()} Prospect Co", f"https://{slug}-demo.example.com", "pipeline_auto_fallback"


class CampaignRunPipelineRequest(BaseModel):
    industry: str = Field(default="B2B SaaS", min_length=2, max_length=200)
    geography: str = Field(default="North America", min_length=2, max_length=200)
    natural_language_icp: Optional[str] = None
    target_company_name: Optional[str] = None
    target_company_url: Optional[str] = None


@router.post("/{campaign_id}/resume")
def resume_campaign(
    campaign_id: str,
    current_user: User = Depends(require_permission("campaigns:run")),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    orch = WorkflowOrchestrator(db)
    return _serialize(orch.resume_campaign(campaign))


@router.post("/{campaign_id}/run-pipeline")
def run_campaign_pipeline(
    campaign_id: str,
    payload: CampaignRunPipelineRequest,
    current_user: User = Depends(require_permission("campaigns:run")),
    db: Session = Depends(get_db),
):
    """Orchestrates Stages 1 -> 5 sequentially and pauses cleanly at Stage 5 Human Approval."""
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")

    orch = WorkflowOrchestrator(db)
    ws_id = current_user.workspace_id

    try:
        # Stage 1: Market Mapping & Intelligence
        s1_run = orch.execute_stage(
            workspace_id=ws_id,
            user_id=current_user.id,
            stage_number=1,
            agent_name="MarketResearchAgent",
            input_payload={
                "industry": payload.industry,
                "geography": payload.geography,
                "target_service": campaign.target_service,
            },
            executor_fn=MarketResearchAgent().run,
            campaign=campaign,
        )
        markets_created = []
        for opp in s1_run.output_payload.get("opportunities", []):
            m = Market(
                workspace_id=ws_id,
                campaign_id=campaign.id,
                industry=opp["industry"],
                sub_industry=opp.get("sub_industry"),
                geography=opp["geography"],
                market_description=opp["market_description"],
                segments=opp.get("segments", []),
                competitor_landscape=opp.get("competitor_landscape", []),
                opportunity_score=opp["opportunity_score"],
                rank=opp["rank"],
                rationale=opp["rationale"],
                research_sources=opp.get("research_sources", []),
                confidence_indicator=opp.get("confidence_indicator", "medium"),
            )
            db.add(m)
            markets_created.append(m)
        db.flush()
        if markets_created:
            campaign.selected_market_id = markets_created[0].id

        # Stage 2: ICP Architecture
        nl_icp = payload.natural_language_icp or f"{payload.industry} companies in {payload.geography} with 50 to 250 employees targeting VP of Marketing and Head of Growth"
        s2_run = orch.execute_stage(
            workspace_id=ws_id,
            user_id=current_user.id,
            stage_number=2,
            agent_name="ICPAgent",
            input_payload={
                "natural_language_input": nl_icp,
                "default_industry": payload.industry,
                "default_geography": payload.geography,
            },
            executor_fn=ICPAgent().run,
            campaign=campaign,
        )
        icp_out = s2_run.output_payload
        icp = ICPProfile(
            workspace_id=ws_id,
            campaign_id=campaign.id,
            name=icp_out["name"],
            natural_language_input=icp_out.get("natural_language_input"),
            industries=icp_out.get("industries", []),
            geographies=icp_out.get("geographies", []),
            company_size_min=icp_out.get("company_size_min"),
            company_size_max=icp_out.get("company_size_max"),
            revenue_range=icp_out.get("revenue_range"),
            decision_maker_roles=icp_out.get("decision_maker_roles", []),
            positive_criteria=icp_out.get("positive_criteria", []),
            negative_criteria=icp_out.get("negative_criteria", []),
            exclusion_rules=icp_out.get("exclusion_rules", []),
        )
        db.add(icp)
        db.flush()
        for p in icp_out.get("personas", []):
            db.add(
                BuyerPersona(
                    icp_profile_id=icp.id,
                    title=p["title"],
                    department=p.get("department"),
                    seniority=p.get("seniority"),
                    pain_points=p.get("pain_points", []),
                    goals=p.get("goals", []),
                    messaging_angle=p.get("messaging_angle"),
                )
            )
        campaign.selected_icp_id = icp.id
        db.flush()

        # Stage 3: Company Intelligence (use linked company, provided target company, or live Tavily auto-discovery)
        company = (
            db.query(Company)
            .filter(Company.workspace_id == ws_id, Company.campaign_id == campaign.id)
            .first()
        )
        if not company:
            if payload.target_company_url:
                raw_url = payload.target_company_url.strip()
                norm_url = raw_url if raw_url.startswith(("http://", "https://")) else f"https://{raw_url}"
                domain = urlparse(norm_url).netloc.lower().replace("www.", "") or raw_url.lower()
                comp_name = (payload.target_company_name or domain.split(".")[0].title()).strip()
                src_provider = "campaign_pipeline"
            else:
                stage1_sources = []
                for m in markets_created:
                    stage1_sources.extend(m.research_sources or [])
                comp_name, norm_url, src_provider = _discover_target_company(
                    payload.industry, payload.geography, stage1_sources
                )
                domain = urlparse(norm_url).netloc.lower().replace("www.", "")

            company = db.query(Company).filter(Company.workspace_id == ws_id, Company.domain == domain).first()
            if not company:
                company = Company(
                    workspace_id=ws_id,
                    campaign_id=campaign.id,
                    name=comp_name,
                    domain=domain,
                    website_url=norm_url,
                    industry=payload.industry,
                    geography=payload.geography,
                    source_provider=src_provider,
                    source_url=norm_url,
                )
                db.add(company)
                db.flush()
            elif not company.campaign_id:
                company.campaign_id = campaign.id
                db.flush()

        audit = None
        leads_created = 0
        outreach_created = 0
        if company:
            s3_run = orch.execute_stage(
                workspace_id=ws_id,
                user_id=current_user.id,
                stage_number=3,
                agent_name="Stage3_ResearchSuite",
                input_payload={
                    "company_id": company.id,
                    "company_name": company.name,
                    "website_url": company.website_url,
                    "industry": company.industry,
                    "target_service": campaign.target_service,
                },
                executor_fn=OpportunityAnalystAgent().run,
                campaign=campaign,
            )
            out3 = s3_run.output_payload
            raw3 = out3.get("raw_research_record", {})
            db.add(
                ResearchRecord(
                    workspace_id=ws_id,
                    company_id=company.id,
                    campaign_id=campaign.id,
                    agent_name="WebsiteAnalystAgent",
                    source_url=raw3.get("source_url", company.website_url),
                    raw_data=raw3.get("raw_data", {}),
                    verification_status=raw3.get("verification_status", "observed"),
                    confidence_score=raw3.get("confidence_score", 0.5),
                )
            )
            audit = CompanyAudit(
                workspace_id=ws_id,
                company_id=company.id,
                campaign_id=campaign.id,
                website_findings=out3.get("website_findings", {}),
                seo_findings=out3.get("seo_findings", {}),
                competitor_findings=out3.get("competitor_findings", {}),
                growth_signals=out3.get("growth_signals", []),
                challenges=out3.get("challenges", []),
                opportunities=out3.get("opportunities", []),
                recommended_service=out3.get("recommended_service", campaign.target_service),
                executive_summary=out3.get("executive_summary", ""),
                evidence_links=out3.get("evidence_links", []),
                overall_score=out3.get("overall_score", 0.0),
                confidence_indicator=out3.get("confidence_indicator", "medium"),
            )
            db.add(audit)
            db.flush()

            # Stage 4: Lead Discovery & Scoring
            existing_contacts = db.query(Contact).filter(Contact.company_id == company.id, Contact.workspace_id == ws_id).all()
            s4_run = orch.execute_stage(
                workspace_id=ws_id,
                user_id=current_user.id,
                stage_number=4,
                agent_name="LeadDiscoveryAgent",
                input_payload={
                    "company": {
                        "id": company.id,
                        "name": company.name,
                        "domain": company.domain,
                        "website_url": company.website_url,
                        "industry": company.industry,
                        "geography": company.geography,
                    },
                    "icp": {
                        "industries": icp.industries,
                        "geographies": icp.geographies,
                        "decision_maker_roles": icp.decision_maker_roles,
                    },
                    "audit_score": audit.overall_score,
                    "contacts": [
                        {
                            "id": c.id,
                            "full_name": c.full_name,
                            "job_title": c.job_title,
                            "email": c.email,
                            "verification_status": c.verification_status,
                            "source_provider": c.source_provider,
                        }
                        for c in existing_contacts
                    ],
                },
                executor_fn=LeadDiscoveryAgent().run,
                campaign=campaign,
            )
            scored_items = sorted(
                s4_run.output_payload.get("scored_leads", []),
                key=lambda x: x["scoring"].get("total_score", 0),
                reverse=True,
            )
            for idx, item in enumerate(scored_items):
                c_data = item["contact"]
                s_data = item["scoring"]
                email_norm = c_data.get("email").lower() if c_data.get("email") else None
                contact = (
                    db.query(Contact).filter(Contact.workspace_id == ws_id, Contact.email == email_norm).first()
                    if email_norm
                    else None
                )
                if not contact:
                    contact = Contact(
                        workspace_id=ws_id,
                        company_id=company.id,
                        full_name=c_data["full_name"],
                        job_title=c_data.get("job_title"),
                        email=email_norm,
                        source_provider=c_data.get("source_provider", "lead_discovery_agent"),
                        source_url=company.website_url,
                        verification_status=c_data.get("verification_status", "unverified"),
                    )
                    db.add(contact)
                    db.flush()

                lead = (
                    db.query(Lead)
                    .filter(Lead.workspace_id == ws_id, Lead.campaign_id == campaign.id, Lead.contact_id == contact.id)
                    .first()
                )
                if not lead:
                    lead = Lead(
                        workspace_id=ws_id,
                        campaign_id=campaign.id,
                        company_id=company.id,
                        contact_id=contact.id,
                        status=s_data["status"],
                        score=s_data["total_score"],
                        icp_match_percentage=s_data["icp_match_percentage"],
                        qualification_rationale=s_data["qualification_rationale"],
                        source=contact.source_provider,
                        verification_status=contact.verification_status,
                    )
                    db.add(lead)
                    db.flush()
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
                leads_created += 1

                # Stage 5: Personalized Outreach for top 2 highest-scored leads (queued for Human Approval — never auto-sent!)
                if idx < 2:
                    s5_run = orch.execute_stage(
                        workspace_id=ws_id,
                        user_id=current_user.id,
                        stage_number=5,
                        agent_name="Stage5_OfferAndCopywriting",
                        input_payload={
                            "lead_id": lead.id,
                            "company_name": company.name,
                            "contact_name": contact.full_name,
                            "contact_title": contact.job_title or "Leader",
                            "target_service": campaign.target_service,
                            "channel": "email",
                            "audit": {
                                "recommended_service": audit.recommended_service,
                                "challenges": audit.challenges,
                            },
                        },
                        executor_fn=CopywritingAgent().run,
                        campaign=campaign,
                    )
                    out5 = s5_run.output_payload
                    db.add(
                        OutreachAsset(
                            workspace_id=ws_id,
                            campaign_id=campaign.id,
                            lead_id=lead.id,
                            channel=out5.get("channel", "email"),
                            matched_service=out5.get("matched_service", campaign.target_service),
                            subject=out5["subject"],
                            body=out5["body"],
                            mini_audit_summary=out5.get("mini_audit_summary"),
                            follow_up_sequence=out5.get("follow_up_sequence", []),
                            approval_status="pending_approval",
                            delivery_status="not_sent",
                        )
                    )
                    outreach_created += 1

        db.commit()
        db.refresh(campaign)
    except WorkflowPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    record_audit_log(
        db=db,
        workspace_id=ws_id,
        user_id=current_user.id,
        action="campaigns.run_pipeline",
        resource_type="campaign",
        resource_id=campaign.id,
        details={
            "markets_created": len(markets_created),
            "icp_id": icp.id,
            "company_researched": company.name if company else None,
            "leads_scored": leads_created,
            "outreach_pending_approval": outreach_created,
        },
    )

    return {
        "campaign": _serialize(campaign),
        "summary": {
            "markets_created": len(markets_created),
            "icp_created": icp.name,
            "company_researched": company.name if company else None,
            "leads_scored": leads_created,
            "outreach_pending_approval": outreach_created,
            "next_step": (
                "Review and approve outreach drafts in Stage 5 (Outreach & Approvals)."
                if outreach_created > 0
                else "Add a target company in Stage 3 (Company Intelligence) to continue."
            ),
        },
    }

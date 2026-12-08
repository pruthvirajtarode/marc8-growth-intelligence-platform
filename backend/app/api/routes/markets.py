from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.agents.stage1_market import MarketResearchAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Campaign, Market, User
from app.orchestrator.engine import WorkflowOrchestrator, WorkflowPausedError

router = APIRouter(prefix="/api/markets", tags=["Stage 1: Market Intelligence"])


class MarketResearchRequest(BaseModel):
    campaign_id: Optional[str] = None
    industry: str = Field(min_length=2, max_length=200)
    geography: str = Field(min_length=2, max_length=200)
    target_service: str = Field(default="B2B Growth & Digital Strategy", max_length=255)
    sub_industries: Optional[List[str]] = None
    idempotency_key: Optional[str] = None


def _serialize(m: Market) -> dict:
    return {
        "id": m.id,
        "campaign_id": m.campaign_id,
        "industry": m.industry,
        "sub_industry": m.sub_industry,
        "geography": m.geography,
        "market_description": m.market_description,
        "segments": m.segments,
        "competitor_landscape": m.competitor_landscape,
        "opportunity_score": m.opportunity_score,
        "rank": m.rank,
        "rationale": m.rationale,
        "research_sources": m.research_sources,
        "confidence_indicator": m.confidence_indicator,
        "research_timestamp": m.research_timestamp.isoformat(),
    }


@router.get("")
def list_markets(
    campaign_id: Optional[str] = Query(default=None),
    industry: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("markets:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Market).filter(Market.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(Market.campaign_id == campaign_id)
    if industry:
        q = q.filter(Market.industry.ilike(f"%{industry}%"))
    items = q.order_by(Market.opportunity_score.desc(), Market.created_at.desc()).all()
    return {"total": len(items), "items": [_serialize(m) for m in items]}


@router.post("/research", status_code=status.HTTP_201_CREATED)
def run_market_research(
    payload: MarketResearchRequest,
    current_user: User = Depends(require_permission("markets:write")),
    db: Session = Depends(get_db),
):
    campaign = None
    if payload.campaign_id:
        campaign = (
            db.query(Campaign)
            .filter(Campaign.id == payload.campaign_id, Campaign.workspace_id == current_user.workspace_id)
            .first()
        )
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found.")

    orchestrator = WorkflowOrchestrator(db)
    agent = MarketResearchAgent()
    try:
        run = orchestrator.execute_stage(
            workspace_id=current_user.workspace_id,
            user_id=current_user.id,
            stage_number=1,
            agent_name=agent.name,
            input_payload=payload.model_dump(),
            executor_fn=agent.run,
            campaign=campaign,
            idempotency_key=payload.idempotency_key,
        )
    except WorkflowPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    created = []
    if run.status == "completed":
        for opp in run.output_payload.get("opportunities", []):
            m = Market(
                workspace_id=current_user.workspace_id,
                campaign_id=campaign.id if campaign else None,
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
            created.append(m)
        db.commit()
        for m in created:
            db.refresh(m)
        if campaign and created and not campaign.selected_market_id:
            campaign.selected_market_id = created[0].id
            db.commit()

    return {
        "agent_run_id": run.id,
        "status": run.status,
        "markets": [_serialize(m) for m in created],
    }

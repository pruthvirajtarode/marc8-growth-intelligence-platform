from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.agents.stage2_icp import ICPAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import BuyerPersona, Campaign, ICPProfile, User
from app.orchestrator.engine import WorkflowOrchestrator, WorkflowPausedError

router = APIRouter(prefix="/api/icp", tags=["Stage 2: ICP Architecture"])


class ICPGenerateRequest(BaseModel):
    campaign_id: Optional[str] = None
    name: Optional[str] = Field(default=None, max_length=255)
    natural_language_input: Optional[str] = None
    industries: List[str] = Field(default_factory=list)
    geographies: List[str] = Field(default_factory=list)
    company_size_min: Optional[int] = Field(default=None, ge=1)
    company_size_max: Optional[int] = Field(default=None, ge=1)
    revenue_range: Optional[str] = None
    decision_maker_roles: List[str] = Field(default_factory=list)
    positive_criteria: List[str] = Field(default_factory=list)
    negative_criteria: List[str] = Field(default_factory=list)
    exclusion_rules: List[str] = Field(default_factory=list)
    personas: Optional[List[Dict[str, Any]]] = None
    idempotency_key: Optional[str] = None


def _serialize(icp: ICPProfile) -> dict:
    return {
        "id": icp.id,
        "campaign_id": icp.campaign_id,
        "name": icp.name,
        "natural_language_input": icp.natural_language_input,
        "industries": icp.industries,
        "geographies": icp.geographies,
        "company_size_min": icp.company_size_min,
        "company_size_max": icp.company_size_max,
        "revenue_range": icp.revenue_range,
        "decision_maker_roles": icp.decision_maker_roles,
        "positive_criteria": icp.positive_criteria,
        "negative_criteria": icp.negative_criteria,
        "exclusion_rules": icp.exclusion_rules,
        "personas": [
            {
                "id": p.id,
                "title": p.title,
                "department": p.department,
                "seniority": p.seniority,
                "pain_points": p.pain_points,
                "goals": p.goals,
                "messaging_angle": p.messaging_angle,
            }
            for p in icp.personas
        ],
        "created_at": icp.created_at.isoformat(),
    }


@router.get("")
def list_icps(
    campaign_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("icp:read")),
    db: Session = Depends(get_db),
):
    q = db.query(ICPProfile).filter(ICPProfile.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(ICPProfile.campaign_id == campaign_id)
    items = q.order_by(ICPProfile.created_at.desc()).all()
    return {"total": len(items), "items": [_serialize(i) for i in items]}


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_icp(
    payload: ICPGenerateRequest,
    current_user: User = Depends(require_permission("icp:write")),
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
    agent = ICPAgent()
    try:
        run = orchestrator.execute_stage(
            workspace_id=current_user.workspace_id,
            user_id=current_user.id,
            stage_number=2,
            agent_name=agent.name,
            input_payload=payload.model_dump(),
            executor_fn=agent.run,
            campaign=campaign,
            idempotency_key=payload.idempotency_key,
        )
    except WorkflowPausedError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    out = run.output_payload
    icp = ICPProfile(
        workspace_id=current_user.workspace_id,
        campaign_id=campaign.id if campaign else None,
        name=out["name"],
        natural_language_input=out.get("natural_language_input"),
        industries=out.get("industries", []),
        geographies=out.get("geographies", []),
        company_size_min=out.get("company_size_min"),
        company_size_max=out.get("company_size_max"),
        revenue_range=out.get("revenue_range"),
        decision_maker_roles=out.get("decision_maker_roles", []),
        positive_criteria=out.get("positive_criteria", []),
        negative_criteria=out.get("negative_criteria", []),
        exclusion_rules=out.get("exclusion_rules", []),
    )
    db.add(icp)
    db.flush()

    for p in out.get("personas", []):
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
    if campaign:
        campaign.selected_icp_id = icp.id
    db.commit()
    db.refresh(icp)

    return {"agent_run_id": run.id, "status": run.status, "icp": _serialize(icp)}

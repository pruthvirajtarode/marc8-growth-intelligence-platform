from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Campaign, User
from app.orchestrator.engine import WorkflowOrchestrator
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

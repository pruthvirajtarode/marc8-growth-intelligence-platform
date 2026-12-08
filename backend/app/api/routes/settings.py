from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Contact, SuppressionEntry, User, Workspace
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/settings", tags=["System Settings"])


class WorkspaceSettingsUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    require_outreach_approval: Optional[bool] = None
    data_retention_days: Optional[int] = Field(default=None, ge=30, le=3650)
    daily_outreach_limit: Optional[int] = Field(default=None, ge=1, le=5000)


class SuppressionCreate(BaseModel):
    email: EmailStr
    reason: str = Field(default="manual_opt_out", max_length=255)


@router.get("")
def get_settings_view(
    current_user: User = Depends(require_permission("settings:read")),
    db: Session = Depends(get_db),
):
    ws = db.query(Workspace).filter(Workspace.id == current_user.workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    suppressions = (
        db.query(SuppressionEntry)
        .filter(SuppressionEntry.workspace_id == ws.id)
        .order_by(SuppressionEntry.created_at.desc())
        .all()
    )
    return {
        "workspace": {
            "id": ws.id,
            "name": ws.name,
            "slug": ws.slug,
            "require_outreach_approval": ws.require_outreach_approval,
            "data_retention_days": ws.data_retention_days,
            "daily_outreach_limit": ws.daily_outreach_limit,
        },
        "suppression_list": [
            {
                "id": s.id,
                "email": s.email,
                "reason": s.reason,
                "created_at": s.created_at.isoformat(),
            }
            for s in suppressions
        ],
    }


@router.patch("")
def update_settings(
    payload: WorkspaceSettingsUpdate,
    current_user: User = Depends(require_permission("settings:write")),
    db: Session = Depends(get_db),
):
    ws = db.query(Workspace).filter(Workspace.id == current_user.workspace_id).first()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found.")
    if payload.name is not None:
        ws.name = payload.name.strip()
    if payload.require_outreach_approval is not None:
        ws.require_outreach_approval = payload.require_outreach_approval
    if payload.data_retention_days is not None:
        ws.data_retention_days = payload.data_retention_days
    if payload.daily_outreach_limit is not None:
        ws.daily_outreach_limit = payload.daily_outreach_limit
    db.commit()
    db.refresh(ws)
    record_audit_log(
        db=db,
        workspace_id=ws.id,
        user_id=current_user.id,
        action="settings.update",
        resource_type="workspace",
        resource_id=ws.id,
        details=payload.model_dump(exclude_none=True),
    )
    return {
        "id": ws.id,
        "name": ws.name,
        "require_outreach_approval": ws.require_outreach_approval,
        "data_retention_days": ws.data_retention_days,
        "daily_outreach_limit": ws.daily_outreach_limit,
    }


@router.post("/suppressions", status_code=status.HTTP_201_CREATED)
def add_suppression(
    payload: SuppressionCreate,
    current_user: User = Depends(require_permission("settings:write")),
    db: Session = Depends(get_db),
):
    email_norm = payload.email.lower()
    existing = (
        db.query(SuppressionEntry)
        .filter(
            SuppressionEntry.workspace_id == current_user.workspace_id,
            SuppressionEntry.email == email_norm,
        )
        .first()
    )
    if existing:
        return {"id": existing.id, "email": existing.email, "reason": existing.reason}

    entry = SuppressionEntry(
        workspace_id=current_user.workspace_id,
        email=email_norm,
        reason=payload.reason,
        added_by=current_user.id,
    )
    db.add(entry)
    # Mark matching contacts suppressed
    db.query(Contact).filter(
        Contact.workspace_id == current_user.workspace_id,
        Contact.email == email_norm,
    ).update({"is_suppressed": True})
    db.commit()
    db.refresh(entry)
    return {"id": entry.id, "email": entry.email, "reason": entry.reason}


@router.delete("/suppressions/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_suppression(
    entry_id: str,
    current_user: User = Depends(require_permission("settings:write")),
    db: Session = Depends(get_db),
):
    entry = (
        db.query(SuppressionEntry)
        .filter(
            SuppressionEntry.id == entry_id,
            SuppressionEntry.workspace_id == current_user.workspace_id,
        )
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Suppression entry not found.")
    db.delete(entry)
    db.commit()

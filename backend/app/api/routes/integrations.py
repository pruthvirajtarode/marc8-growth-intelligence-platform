from datetime import datetime, timezone
from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.config import get_settings
from app.core.database import get_db
from app.models.entities import IntegrationConfig, User
from app.services.audit import record_audit_log
from app.services.bootstrap import DEFAULT_INTEGRATIONS, _detect_initial_status

router = APIRouter(prefix="/api/integrations", tags=["Integrations"])


class IntegrationUpdateRequest(BaseModel):
    is_enabled: Optional[bool] = None
    config_metadata: Optional[Dict[str, Any]] = None


def _serialize(i: IntegrationConfig) -> dict:
    return {
        "id": i.id,
        "category": i.category,
        "provider_name": i.provider_name,
        "status": i.status,
        "is_enabled": i.is_enabled,
        "config_metadata": i.config_metadata,
        "last_checked_at": i.last_checked_at.isoformat() if i.last_checked_at else None,
        "last_check_message": i.last_check_message,
    }


@router.get("")
def list_integrations(
    current_user: User = Depends(require_permission("integrations:read")),
    db: Session = Depends(get_db),
):
    items = (
        db.query(IntegrationConfig)
        .filter(IntegrationConfig.workspace_id == current_user.workspace_id)
        .order_by(IntegrationConfig.category, IntegrationConfig.provider_name)
        .all()
    )
    existing_keys = {(i.category, i.provider_name) for i in items}
    missing = [row for row in DEFAULT_INTEGRATIONS if (row[0], row[1]) not in existing_keys]
    if missing:
        settings = get_settings()
        for category, provider_name, description in missing:
            status_val = _detect_initial_status(category, provider_name, settings)
            db.add(
                IntegrationConfig(
                    workspace_id=current_user.workspace_id,
                    category=category,
                    provider_name=provider_name,
                    status=status_val,
                    is_enabled=True,
                    config_metadata={"description": description, "mode": status_val},
                )
            )
        db.commit()
        items = (
            db.query(IntegrationConfig)
            .filter(IntegrationConfig.workspace_id == current_user.workspace_id)
            .order_by(IntegrationConfig.category, IntegrationConfig.provider_name)
            .all()
        )
    return {"total": len(items), "items": [_serialize(i) for i in items]}


@router.patch("/{integration_id}")
def update_integration(
    integration_id: str,
    payload: IntegrationUpdateRequest,
    current_user: User = Depends(require_permission("integrations:write")),
    db: Session = Depends(get_db),
):
    item = (
        db.query(IntegrationConfig)
        .filter(
            IntegrationConfig.id == integration_id,
            IntegrationConfig.workspace_id == current_user.workspace_id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Integration not found.")
    if payload.is_enabled is not None:
        item.is_enabled = payload.is_enabled
    if payload.config_metadata is not None:
        # Never store raw secret keys in metadata
        sanitized = {k: v for k, v in payload.config_metadata.items() if "key" not in k.lower() and "secret" not in k.lower() and "password" not in k.lower()}
        item.config_metadata = {**(item.config_metadata or {}), **sanitized}
    db.commit()
    db.refresh(item)
    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="integrations.update",
        resource_type="integration",
        resource_id=item.id,
        details={"provider_name": item.provider_name, "is_enabled": item.is_enabled},
    )
    return _serialize(item)


@router.post("/{integration_id}/test")
def test_integration(
    integration_id: str,
    current_user: User = Depends(require_permission("integrations:write")),
    db: Session = Depends(get_db),
):
    item = (
        db.query(IntegrationConfig)
        .filter(
            IntegrationConfig.id == integration_id,
            IntegrationConfig.workspace_id == current_user.workspace_id,
        )
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail="Integration not found.")
    settings = get_settings()
    detected = _detect_initial_status(item.category, item.provider_name, settings)
    item.status = detected
    item.last_checked_at = datetime.now(timezone.utc)
    if detected == "configured":
        item.last_check_message = "Environment credentials detected and adapter is active."
    else:
        item.last_check_message = (
            "No live credentials configured in environment variables. Running in development sandbox mode. "
            "See docs/INTEGRATION_SETUP.md to connect a live provider."
        )
    db.commit()
    db.refresh(item)
    return _serialize(item)

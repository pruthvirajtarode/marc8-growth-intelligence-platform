from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.core.security import hash_password
from app.models.entities import AuditLog, Role, User
from app.services.audit import record_audit_log

router = APIRouter(prefix="/api/users", tags=["Users & Roles"])


class UserCreateRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    role_name: str


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    role_name: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("/roles")
def list_roles(
    current_user: User = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    roles = db.query(Role).order_by(Role.name).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "display_name": r.display_name,
            "description": r.description,
            "permissions": r.permissions,
        }
        for r in roles
    ]


@router.get("")
def list_users(
    current_user: User = Depends(require_permission("users:read")),
    db: Session = Depends(get_db),
):
    users = (
        db.query(User)
        .filter(User.workspace_id == current_user.workspace_id)
        .order_by(User.created_at.desc())
        .all()
    )
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.name if u.role else None,
            "role_display_name": u.role.display_name if u.role else None,
            "is_active": u.is_active,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        }
        for u in users
    ]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreateRequest,
    current_user: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if not role:
        raise HTTPException(status_code=400, detail=f"Invalid role '{payload.role_name}'.")

    user = User(
        workspace_id=current_user.workspace_id,
        role_id=role.id,
        email=payload.email.lower(),
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="users.create",
        resource_type="user",
        resource_id=user.id,
        details={"email": user.email, "role": role.name},
    )
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": role.name,
        "role_display_name": role.display_name,
        "is_active": user.is_active,
    }


@router.patch("/{user_id}")
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    current_user: User = Depends(require_permission("users:write")),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(User.id == user_id, User.workspace_id == current_user.workspace_id)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.role_name is not None:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if not role:
            raise HTTPException(status_code=400, detail=f"Invalid role '{payload.role_name}'.")
        user.role_id = role.id

    db.commit()
    db.refresh(user)
    record_audit_log(
        db=db,
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        action="users.update",
        resource_type="user",
        resource_id=user.id,
        details={"role": user.role.name, "is_active": user.is_active},
    )
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role.name,
        "role_display_name": user.role.display_name,
        "is_active": user.is_active,
    }


@router.get("/audit-logs")
def get_audit_logs(
    limit: int = 50,
    current_user: User = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.workspace_id == current_user.workspace_id)
        .order_by(AuditLog.created_at.desc())
        .limit(min(limit, 200))
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "user_id": l.user_id,
            "details": l.details,
            "ip_address": l.ip_address,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Company, Contact, SuppressionEntry, User

router = APIRouter(prefix="/api/contacts", tags=["Stage 4: Contacts"])


class ContactCreate(BaseModel):
    company_id: str
    full_name: str = Field(min_length=2, max_length=200)
    job_title: Optional[str] = None
    department: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    verification_status: str = Field(default="unverified")


def _serialize(c: Contact, company_name: Optional[str] = None) -> dict:
    return {
        "id": c.id,
        "company_id": c.company_id,
        "company_name": company_name,
        "full_name": c.full_name,
        "job_title": c.job_title,
        "department": c.department,
        "email": c.email,
        "phone": c.phone,
        "linkedin_url": c.linkedin_url,
        "source_provider": c.source_provider,
        "source_url": c.source_url,
        "verification_status": c.verification_status,
        "is_suppressed": c.is_suppressed,
        "created_at": c.created_at.isoformat(),
    }


@router.get("")
def list_contacts(
    company_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("leads:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Contact).filter(Contact.workspace_id == current_user.workspace_id)
    if company_id:
        q = q.filter(Contact.company_id == company_id)
    items = q.order_by(Contact.created_at.desc()).all()
    comp_map = {
        c.id: c.name
        for c in db.query(Company).filter(Company.workspace_id == current_user.workspace_id).all()
    }
    return {"total": len(items), "items": [_serialize(c, comp_map.get(c.company_id)) for c in items]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_contact(
    payload: ContactCreate,
    current_user: User = Depends(require_permission("leads:write")),
    db: Session = Depends(get_db),
):
    company = (
        db.query(Company)
        .filter(Company.id == payload.company_id, Company.workspace_id == current_user.workspace_id)
        .first()
    )
    if not company:
        raise HTTPException(status_code=404, detail="Company not found.")

    email_norm = payload.email.lower() if payload.email else None
    if email_norm:
        existing = (
            db.query(Contact)
            .filter(Contact.workspace_id == current_user.workspace_id, Contact.email == email_norm)
            .first()
        )
        if existing:
            return {"deduplicated": True, "contact": _serialize(existing, company.name)}

    suppressed = False
    if email_norm:
        suppressed = (
            db.query(SuppressionEntry)
            .filter(
                SuppressionEntry.workspace_id == current_user.workspace_id,
                SuppressionEntry.email == email_norm,
            )
            .first()
            is not None
        )

    contact = Contact(
        workspace_id=current_user.workspace_id,
        company_id=company.id,
        full_name=payload.full_name.strip(),
        job_title=payload.job_title,
        department=payload.department,
        email=email_norm,
        phone=payload.phone,
        linkedin_url=payload.linkedin_url,
        source_provider="manual_entry",
        source_url=company.website_url,
        verification_status=payload.verification_status if payload.verification_status in ("unverified", "verified", "risky", "invalid") else "unverified",
        is_suppressed=suppressed,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return {"deduplicated": False, "contact": _serialize(contact, company.name)}

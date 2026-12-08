from typing import Optional
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import Company, CompanyAudit, User

router = APIRouter(prefix="/api/companies", tags=["Stage 3: Companies"])


class CompanyCreate(BaseModel):
    campaign_id: Optional[str] = None
    name: str = Field(min_length=2, max_length=255)
    website_url: str = Field(min_length=4, max_length=500)
    industry: Optional[str] = None
    geography: Optional[str] = None
    employee_count: Optional[int] = Field(default=None, ge=1)
    description: Optional[str] = None


def _extract_domain(url: str) -> str:
    normalized = url if url.startswith(("http://", "https://")) else f"https://{url}"
    host = urlparse(normalized).netloc.lower()
    return host.replace("www.", "") or url.lower()


def _serialize(c: Company, latest_audit: Optional[CompanyAudit] = None) -> dict:
    return {
        "id": c.id,
        "campaign_id": c.campaign_id,
        "name": c.name,
        "domain": c.domain,
        "website_url": c.website_url,
        "industry": c.industry,
        "geography": c.geography,
        "employee_count": c.employee_count,
        "description": c.description,
        "technologies": c.technologies,
        "source_provider": c.source_provider,
        "source_url": c.source_url,
        "verification_status": c.verification_status,
        "captured_at": c.captured_at.isoformat(),
        "latest_audit_id": latest_audit.id if latest_audit else None,
        "latest_audit_score": latest_audit.overall_score if latest_audit else None,
        "recommended_service": latest_audit.recommended_service if latest_audit else None,
    }


@router.get("")
def list_companies(
    campaign_id: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(require_permission("companies:read")),
    db: Session = Depends(get_db),
):
    q = db.query(Company).filter(Company.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(Company.campaign_id == campaign_id)
    if search:
        q = q.filter((Company.name.ilike(f"%{search}%")) | (Company.domain.ilike(f"%{search}%")))
    total = q.count()
    items = q.order_by(Company.created_at.desc()).offset(skip).limit(min(limit, 100)).all()

    result = []
    for c in items:
        audit = (
            db.query(CompanyAudit)
            .filter(CompanyAudit.company_id == c.id)
            .order_by(CompanyAudit.created_at.desc())
            .first()
        )
        result.append(_serialize(c, audit))
    return {"total": total, "items": result}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_company(
    payload: CompanyCreate,
    current_user: User = Depends(require_permission("companies:write")),
    db: Session = Depends(get_db),
):
    domain = _extract_domain(payload.website_url)
    # Deduplicate by workspace + domain (PRD §3.1)
    existing = (
        db.query(Company)
        .filter(Company.workspace_id == current_user.workspace_id, Company.domain == domain)
        .first()
    )
    if existing:
        if payload.campaign_id and not existing.campaign_id:
            existing.campaign_id = payload.campaign_id
            db.commit()
            db.refresh(existing)
        return {"deduplicated": True, "company": _serialize(existing)}

    normalized_url = (
        payload.website_url
        if payload.website_url.startswith(("http://", "https://"))
        else f"https://{payload.website_url}"
    )
    company = Company(
        workspace_id=current_user.workspace_id,
        campaign_id=payload.campaign_id,
        name=payload.name.strip(),
        domain=domain,
        website_url=normalized_url,
        industry=payload.industry,
        geography=payload.geography,
        employee_count=payload.employee_count,
        description=payload.description,
        source_provider="manual_entry",
        source_url=normalized_url,
        verification_status="unverified",
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    return {"deduplicated": False, "company": _serialize(company)}

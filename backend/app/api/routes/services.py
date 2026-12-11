from typing import Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from app.api.deps import get_current_user
from app.integrations.providers import WebsiteAnalyzerAdapter
from app.models.entities import User
from app.services.canvasa_catalog import get_catalog_summary, recommend_canvasa_services

router = APIRouter(prefix="/api/services", tags=["CANVASA Services Catalogue"])


class ServiceRecommendRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=200)
    website_url: Optional[str] = None
    industry: str = Field(default="B2B SaaS", max_length=200)
    business_requirements: str = Field(default="", max_length=2000)


@router.get("")
def list_canvasa_services(
    division: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
):
    summary = get_catalog_summary()
    divisions = summary["divisions"]

    if division:
        divisions = [d for d in divisions if d["id"] == division or d["name"].lower() == division.lower()]

    if search:
        q = search.strip().lower()
        filtered = []
        for div in divisions:
            matched_cats = []
            for cat in div["categories"]:
                matched_svcs = [
                    s
                    for s in cat["services"]
                    if q in s["name"].lower()
                    or q in s["description"].lower()
                    or q in cat["name"].lower()
                    or q in cat["code"].lower()
                ]
                if matched_svcs:
                    matched_cats.append({**cat, "services": matched_svcs})
            if matched_cats or q in div["name"].lower() or q in div["scope"].lower():
                filtered.append({**div, "categories": matched_cats or div["categories"]})
        divisions = filtered

    return {
        "total_divisions": summary["total_divisions"],
        "total_categories": summary["total_categories"],
        "total_services": summary["total_services"],
        "divisions": divisions,
    }


@router.post("/recommend")
def recommend_services_for_prospect(
    payload: ServiceRecommendRequest,
    current_user: User = Depends(get_current_user),
):
    raw_site = None
    site_source = None
    if payload.website_url and payload.website_url.strip():
        adapter = WebsiteAnalyzerAdapter()
        site_res = adapter.inspect_url(payload.website_url.strip())
        raw_site = site_res.data
        site_source = site_res.source_url

    recs = recommend_canvasa_services(
        industry=payload.industry,
        requirements=payload.business_requirements,
        raw_site=raw_site,
    )
    return {
        "company_name": payload.company_name,
        "industry": payload.industry,
        "website_inspected": site_source,
        "website_verification": (raw_site or {}).get("verification_status") if raw_site else "not_provided",
        "detected_technologies": (raw_site or {}).get("detected_technologies", []),
        "recommendations": recs,
    }

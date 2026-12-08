from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.agents.stage8_revenue import RevenueOptimizationAgent
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import (
    AgentRun,
    AnalyticsSnapshot,
    AuditLog,
    Campaign,
    Company,
    Conversation,
    Lead,
    Market,
    Meeting,
    Message,
    OutreachAsset,
    RevenueRecord,
    User,
)
from app.orchestrator.engine import WorkflowOrchestrator

router = APIRouter(prefix="/api/analytics", tags=["Stage 8: Analytics & Revenue Optimization"])


class RevenueCreateRequest(BaseModel):
    campaign_id: str
    company_id: Optional[str] = None
    lead_id: Optional[str] = None
    opportunity_name: str = Field(min_length=2, max_length=255)
    stage: str = Field(default="opportunity", pattern="^(opportunity|proposal|negotiation|closed_won|closed_lost)$")
    estimated_pipeline_value: float = Field(default=0.0, ge=0)
    actual_closed_revenue: float = Field(default=0.0, ge=0)
    currency: str = Field(default="USD", max_length=10)
    notes: Optional[str] = None


class WeeklyReportRequest(BaseModel):
    campaign_id: Optional[str] = None
    period_label: str = Field(default="Current Week")


def _compute_metrics(db: Session, workspace_id: str, campaign_id: Optional[str] = None) -> dict:
    camp_q = db.query(Campaign).filter(Campaign.workspace_id == workspace_id)
    mkt_q = db.query(Market).filter(Market.workspace_id == workspace_id)
    comp_q = db.query(Company).filter(Company.workspace_id == workspace_id)
    lead_q = db.query(Lead).filter(Lead.workspace_id == workspace_id)
    out_q = db.query(OutreachAsset).filter(OutreachAsset.workspace_id == workspace_id)
    conv_q = db.query(Conversation).filter(Conversation.workspace_id == workspace_id)
    meet_q = db.query(Meeting).filter(Meeting.workspace_id == workspace_id)
    rev_q = db.query(RevenueRecord).filter(RevenueRecord.workspace_id == workspace_id)

    if campaign_id:
        mkt_q = mkt_q.filter(Market.campaign_id == campaign_id)
        comp_q = comp_q.filter(Company.campaign_id == campaign_id)
        lead_q = lead_q.filter(Lead.campaign_id == campaign_id)
        out_q = out_q.filter(OutreachAsset.campaign_id == campaign_id)
        conv_q = conv_q.filter(Conversation.campaign_id == campaign_id)
        meet_q = meet_q.filter(Meeting.campaign_id == campaign_id)
        rev_q = rev_q.filter(RevenueRecord.campaign_id == campaign_id)

    total_campaigns = camp_q.count()
    markets_researched = mkt_q.count()
    companies_discovered = comp_q.count()
    total_leads = lead_q.count()
    qualified_leads = lead_q.filter(Lead.status.in_(["qualified", "contacted", "warm", "meeting_booked", "handoff"])).count()
    outreach_generated = out_q.count()
    outreach_sent = out_q.filter(OutreachAsset.delivery_status.in_(["sent_sandbox", "sent_live"])).count()
    outreach_pending_approval = out_q.filter(OutreachAsset.approval_status == "pending_approval").count()

    conv_ids = [c.id for c in conv_q.all()]
    replies_received = (
        db.query(Message)
        .filter(Message.conversation_id.in_(conv_ids), Message.direction == "inbound")
        .count()
        if conv_ids
        else 0
    )
    reply_rate_pct = round((replies_received / outreach_sent) * 100.0, 1) if outreach_sent > 0 else 0.0

    meetings_scheduled = meet_q.count()
    meetings_confirmed = meet_q.filter(Meeting.status == "confirmed", Meeting.provider_confirmed.is_(True)).count()

    opportunities_generated = rev_q.count()
    estimated_pipeline = float(
        rev_q.with_entities(func.coalesce(func.sum(RevenueRecord.estimated_pipeline_value), 0.0)).scalar() or 0.0
    )
    actual_closed_revenue = float(
        rev_q.filter(RevenueRecord.stage == "closed_won")
        .with_entities(func.coalesce(func.sum(RevenueRecord.actual_closed_revenue), 0.0))
        .scalar()
        or 0.0
    )

    return {
        "total_campaigns": total_campaigns,
        "markets_researched": markets_researched,
        "companies_discovered": companies_discovered,
        "total_leads": total_leads,
        "qualified_leads": qualified_leads,
        "outreach_generated": outreach_generated,
        "outreach_sent": outreach_sent,
        "outreach_pending_approval": outreach_pending_approval,
        "replies_received": replies_received,
        "reply_rate_pct": reply_rate_pct,
        "meetings_scheduled": meetings_scheduled,
        "meetings_confirmed": meetings_confirmed,
        "opportunities_generated": opportunities_generated,
        "estimated_pipeline_value": round(estimated_pipeline, 2),
        "actual_closed_revenue": round(actual_closed_revenue, 2),
    }


@router.get("/dashboard")
def get_dashboard(
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    ws_id = current_user.workspace_id
    kpis = _compute_metrics(db, ws_id)

    recent_runs = (
        db.query(AgentRun)
        .filter(AgentRun.workspace_id == ws_id)
        .order_by(AgentRun.created_at.desc())
        .limit(8)
        .all()
    )
    recent_audit = (
        db.query(AuditLog)
        .filter(AuditLog.workspace_id == ws_id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
        .all()
    )
    campaigns = (
        db.query(Campaign)
        .filter(Campaign.workspace_id == ws_id)
        .order_by(Campaign.created_at.desc())
        .limit(10)
        .all()
    )
    campaign_perf = []
    for c in campaigns:
        cm = _compute_metrics(db, ws_id, c.id)
        campaign_perf.append(
            {
                "id": c.id,
                "name": c.name,
                "status": c.status,
                "current_stage": c.current_stage,
                "companies_discovered": cm["companies_discovered"],
                "qualified_leads": cm["qualified_leads"],
                "outreach_sent": cm["outreach_sent"],
                "replies_received": cm["replies_received"],
                "meetings_confirmed": cm["meetings_confirmed"],
                "estimated_pipeline_value": cm["estimated_pipeline_value"],
                "actual_closed_revenue": cm["actual_closed_revenue"],
            }
        )

    return {
        "kpis": kpis,
        "agent_runs": [
            {
                "id": r.id,
                "stage_number": r.stage_number,
                "agent_name": r.agent_name,
                "status": r.status,
                "duration_ms": r.duration_ms,
                "provider_mode": r.provider_mode,
                "created_at": r.created_at.isoformat(),
            }
            for r in recent_runs
        ],
        "recent_activities": [
            {
                "id": a.id,
                "action": a.action,
                "resource_type": a.resource_type,
                "resource_id": a.resource_id,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_audit
        ],
        "campaign_performance": campaign_perf,
    }


@router.get("/revenue")
def list_revenue_records(
    campaign_id: Optional[str] = Query(default=None),
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    q = db.query(RevenueRecord).filter(RevenueRecord.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(RevenueRecord.campaign_id == campaign_id)
    items = q.order_by(RevenueRecord.created_at.desc()).all()
    return {
        "total": len(items),
        "items": [
            {
                "id": r.id,
                "campaign_id": r.campaign_id,
                "company_id": r.company_id,
                "lead_id": r.lead_id,
                "opportunity_name": r.opportunity_name,
                "stage": r.stage,
                "estimated_pipeline_value": r.estimated_pipeline_value,
                "actual_closed_revenue": r.actual_closed_revenue,
                "currency": r.currency,
                "closed_at": r.closed_at.isoformat() if r.closed_at else None,
                "notes": r.notes,
                "created_at": r.created_at.isoformat(),
            }
            for r in items
        ],
    }


@router.post("/revenue", status_code=status.HTTP_201_CREATED)
def create_revenue_record(
    payload: RevenueCreateRequest,
    current_user: User = Depends(require_permission("revenue:write")),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == payload.campaign_id, Campaign.workspace_id == current_user.workspace_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")
    # Enforce integrity: actual_closed_revenue only recorded when stage == closed_won
    closed_val = payload.actual_closed_revenue if payload.stage == "closed_won" else 0.0
    record = RevenueRecord(
        workspace_id=current_user.workspace_id,
        campaign_id=payload.campaign_id,
        company_id=payload.company_id,
        lead_id=payload.lead_id,
        opportunity_name=payload.opportunity_name.strip(),
        stage=payload.stage,
        estimated_pipeline_value=payload.estimated_pipeline_value,
        actual_closed_revenue=closed_val,
        currency=payload.currency,
        closed_at=datetime.now(timezone.utc) if payload.stage == "closed_won" else None,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {
        "id": record.id,
        "opportunity_name": record.opportunity_name,
        "stage": record.stage,
        "estimated_pipeline_value": record.estimated_pipeline_value,
        "actual_closed_revenue": record.actual_closed_revenue,
    }


@router.get("/reports")
def list_weekly_reports(
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    snaps = (
        db.query(AnalyticsSnapshot)
        .filter(AnalyticsSnapshot.workspace_id == current_user.workspace_id)
        .order_by(AnalyticsSnapshot.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "total": len(snaps),
        "items": [
            {
                "id": s.id,
                "campaign_id": s.campaign_id,
                "report_type": s.report_type,
                "period_label": s.period_label,
                "metrics": s.metrics,
                "recommendations": s.recommendations,
                "summary": s.summary,
                "created_at": s.created_at.isoformat(),
            }
            for s in snaps
        ],
    }


@router.post("/weekly-report", status_code=status.HTTP_201_CREATED)
def generate_weekly_report(
    payload: WeeklyReportRequest,
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    campaign = None
    if payload.campaign_id:
        campaign = (
            db.query(Campaign)
            .filter(Campaign.id == payload.campaign_id, Campaign.workspace_id == current_user.workspace_id)
            .first()
        )
    metrics = _compute_metrics(db, current_user.workspace_id, payload.campaign_id)
    orchestrator = WorkflowOrchestrator(db)
    agent = RevenueOptimizationAgent()
    run = orchestrator.execute_stage(
        workspace_id=current_user.workspace_id,
        user_id=current_user.id,
        stage_number=8,
        agent_name=agent.name,
        input_payload={"metrics": metrics, "period_label": payload.period_label},
        executor_fn=agent.run,
        campaign=campaign,
    )
    out = run.output_payload
    snap = AnalyticsSnapshot(
        workspace_id=current_user.workspace_id,
        campaign_id=payload.campaign_id,
        report_type="weekly_growth_report",
        period_label=payload.period_label,
        metrics=out["metrics"],
        recommendations=out["recommendations"],
        summary=out["summary"],
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return {
        "agent_run_id": run.id,
        "report": {
            "id": snap.id,
            "period_label": snap.period_label,
            "metrics": snap.metrics,
            "recommendations": snap.recommendations,
            "summary": snap.summary,
            "created_at": snap.created_at.isoformat(),
        },
    }

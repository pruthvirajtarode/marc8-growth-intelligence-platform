from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, text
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
    """Computes all workspace or campaign KPIs in a single SQL round-trip for low-latency remote DBs."""
    camp_filter = "AND campaign_id = :cid" if campaign_id else ""
    params = {"ws": workspace_id}
    if campaign_id:
        params["cid"] = campaign_id

    row = db.execute(
        text(
            f"""
            SELECT
                (SELECT COUNT(*) FROM campaigns WHERE workspace_id = :ws) AS total_campaigns,
                (SELECT COUNT(*) FROM markets WHERE workspace_id = :ws {camp_filter}) AS markets_researched,
                (SELECT COUNT(*) FROM companies WHERE workspace_id = :ws {camp_filter}) AS companies_discovered,
                (SELECT COUNT(*) FROM leads WHERE workspace_id = :ws {camp_filter}) AS total_leads,
                (SELECT COUNT(*) FROM leads WHERE workspace_id = :ws {camp_filter}
                    AND status IN ('qualified','contacted','warm','meeting_booked','handoff')) AS qualified_leads,
                (SELECT COUNT(*) FROM outreach_assets WHERE workspace_id = :ws {camp_filter}) AS outreach_generated,
                (SELECT COUNT(*) FROM outreach_assets WHERE workspace_id = :ws {camp_filter}
                    AND delivery_status IN ('sent_sandbox','sent_live')) AS outreach_sent,
                (SELECT COUNT(*) FROM outreach_assets WHERE workspace_id = :ws {camp_filter}
                    AND approval_status = 'pending_approval') AS outreach_pending_approval,
                (SELECT COUNT(*) FROM messages m
                    JOIN conversations c ON c.id = m.conversation_id
                    WHERE c.workspace_id = :ws {"AND c.campaign_id = :cid" if campaign_id else ""}
                    AND m.direction = 'inbound') AS replies_received,
                (SELECT COUNT(*) FROM meetings WHERE workspace_id = :ws {camp_filter}) AS meetings_scheduled,
                (SELECT COUNT(*) FROM meetings WHERE workspace_id = :ws {camp_filter}
                    AND status = 'confirmed' AND provider_confirmed = true) AS meetings_confirmed,
                (SELECT COUNT(*) FROM revenue_records WHERE workspace_id = :ws {camp_filter}) AS opportunities_generated,
                (SELECT COALESCE(SUM(estimated_pipeline_value), 0) FROM revenue_records WHERE workspace_id = :ws {camp_filter}) AS estimated_pipeline_value,
                (SELECT COALESCE(SUM(actual_closed_revenue), 0) FROM revenue_records WHERE workspace_id = :ws {camp_filter}
                    AND stage = 'closed_won') AS actual_closed_revenue
            """
        ),
        params,
    ).mappings().one()

    outreach_sent = int(row["outreach_sent"] or 0)
    replies_received = int(row["replies_received"] or 0)
    reply_rate_pct = round((replies_received / outreach_sent) * 100.0, 1) if outreach_sent > 0 else 0.0

    return {
        "total_campaigns": int(row["total_campaigns"] or 0),
        "markets_researched": int(row["markets_researched"] or 0),
        "companies_discovered": int(row["companies_discovered"] or 0),
        "total_leads": int(row["total_leads"] or 0),
        "qualified_leads": int(row["qualified_leads"] or 0),
        "outreach_generated": int(row["outreach_generated"] or 0),
        "outreach_sent": outreach_sent,
        "outreach_pending_approval": int(row["outreach_pending_approval"] or 0),
        "replies_received": replies_received,
        "reply_rate_pct": reply_rate_pct,
        "meetings_scheduled": int(row["meetings_scheduled"] or 0),
        "meetings_confirmed": int(row["meetings_confirmed"] or 0),
        "opportunities_generated": int(row["opportunities_generated"] or 0),
        "estimated_pipeline_value": round(float(row["estimated_pipeline_value"] or 0.0), 2),
        "actual_closed_revenue": round(float(row["actual_closed_revenue"] or 0.0), 2),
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

    # Single aggregated SQL query for all campaigns instead of N+1 queries
    camp_rows = db.execute(
        text(
            """
            SELECT
                c.id,
                c.name,
                c.status,
                c.current_stage,
                (SELECT COUNT(*) FROM companies co WHERE co.campaign_id = c.id) AS companies_discovered,
                (SELECT COUNT(*) FROM leads l WHERE l.campaign_id = c.id
                    AND l.status IN ('qualified','contacted','warm','meeting_booked','handoff')) AS qualified_leads,
                (SELECT COUNT(*) FROM outreach_assets o WHERE o.campaign_id = c.id
                    AND o.delivery_status IN ('sent_sandbox','sent_live')) AS outreach_sent,
                (SELECT COUNT(*) FROM messages m JOIN conversations cv ON cv.id = m.conversation_id
                    WHERE cv.campaign_id = c.id AND m.direction = 'inbound') AS replies_received,
                (SELECT COUNT(*) FROM meetings mt WHERE mt.campaign_id = c.id
                    AND mt.status = 'confirmed' AND mt.provider_confirmed = true) AS meetings_confirmed,
                (SELECT COALESCE(SUM(r.estimated_pipeline_value), 0) FROM revenue_records r
                    WHERE r.campaign_id = c.id) AS estimated_pipeline_value,
                (SELECT COALESCE(SUM(r.actual_closed_revenue), 0) FROM revenue_records r
                    WHERE r.campaign_id = c.id AND r.stage = 'closed_won') AS actual_closed_revenue
            FROM campaigns c
            WHERE c.workspace_id = :ws
            ORDER BY c.created_at DESC
            LIMIT 10
            """
        ),
        {"ws": ws_id},
    ).mappings().all()

    campaign_perf = [
        {
            "id": r["id"],
            "name": r["name"],
            "status": r["status"],
            "current_stage": int(r["current_stage"] or 1),
            "companies_discovered": int(r["companies_discovered"] or 0),
            "qualified_leads": int(r["qualified_leads"] or 0),
            "outreach_sent": int(r["outreach_sent"] or 0),
            "replies_received": int(r["replies_received"] or 0),
            "meetings_confirmed": int(r["meetings_confirmed"] or 0),
            "estimated_pipeline_value": round(float(r["estimated_pipeline_value"] or 0.0), 2),
            "actual_closed_revenue": round(float(r["actual_closed_revenue"] or 0.0), 2),
        }
        for r in camp_rows
    ]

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

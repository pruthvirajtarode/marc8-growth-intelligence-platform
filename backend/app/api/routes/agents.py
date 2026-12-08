from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.api.deps import require_permission
from app.core.database import get_db
from app.models.entities import AgentRun, ExecutionLog, User

router = APIRouter(prefix="/api/agents", tags=["AI Agent Monitoring"])


def _serialize_run(r: AgentRun) -> dict:
    return {
        "id": r.id,
        "campaign_id": r.campaign_id,
        "stage_number": r.stage_number,
        "agent_name": r.agent_name,
        "status": r.status,
        "idempotency_key": r.idempotency_key,
        "input_payload": r.input_payload,
        "output_payload": r.output_payload,
        "error_message": r.error_message,
        "retry_count": r.retry_count,
        "duration_ms": r.duration_ms,
        "prompt_tokens": r.prompt_tokens,
        "completion_tokens": r.completion_tokens,
        "estimated_cost_usd": r.estimated_cost_usd,
        "provider_mode": r.provider_mode,
        "started_at": r.started_at.isoformat() if r.started_at else None,
        "completed_at": r.completed_at.isoformat() if r.completed_at else None,
        "created_at": r.created_at.isoformat(),
    }


@router.get("/runs")
def list_agent_runs(
    campaign_id: Optional[str] = Query(default=None),
    stage_number: Optional[int] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = 50,
    current_user: User = Depends(require_permission("agents:read")),
    db: Session = Depends(get_db),
):
    q = db.query(AgentRun).filter(AgentRun.workspace_id == current_user.workspace_id)
    if campaign_id:
        q = q.filter(AgentRun.campaign_id == campaign_id)
    if stage_number is not None:
        q = q.filter(AgentRun.stage_number == stage_number)
    if status_filter:
        q = q.filter(AgentRun.status == status_filter)
    total = q.count()
    runs = q.order_by(AgentRun.created_at.desc()).limit(min(limit, 200)).all()
    return {"total": total, "items": [_serialize_run(r) for r in runs]}


@router.get("/runs/{run_id}")
def get_agent_run(
    run_id: str,
    current_user: User = Depends(require_permission("agents:read")),
    db: Session = Depends(get_db),
):
    run = (
        db.query(AgentRun)
        .filter(AgentRun.id == run_id, AgentRun.workspace_id == current_user.workspace_id)
        .first()
    )
    if not run:
        raise HTTPException(status_code=404, detail="Agent run not found.")
    logs = (
        db.query(ExecutionLog)
        .filter(ExecutionLog.agent_run_id == run.id)
        .order_by(ExecutionLog.logged_at.asc())
        .all()
    )
    data = _serialize_run(run)
    data["logs"] = [
        {
            "id": l.id,
            "level": l.level,
            "message": l.message,
            "details": l.details,
            "logged_at": l.logged_at.isoformat(),
        }
        for l in logs
    ]
    return data

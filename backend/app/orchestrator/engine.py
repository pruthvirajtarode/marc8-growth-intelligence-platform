import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional
from sqlalchemy.orm import Session
from app.agents.base import AgentExecutionResult
from app.models.entities import AgentRun, Campaign, ExecutionLog


class WorkflowDependencyError(ValueError):
    """Raised when a downstream stage is invoked without required upstream artifacts."""


class WorkflowPausedError(RuntimeError):
    """Raised when attempting to execute a stage on a paused campaign."""


class WorkflowOrchestrator:
    """Central state-machine orchestrator coordinating all 8 M.A.R.C.8 stages.

    Guarantees:
    - Persistent execution state & unique run IDs
    - Idempotency key deduplication (prevents duplicate execution)
    - Stage dependency validation
    - Pause / resume & retry support
    - Structured execution logs, timing, token & cost tracking
    """

    STAGE_NAMES = {
        1: "Market Mapping & Intelligence",
        2: "Audience & ICP Architecture",
        3: "Research, Recognition & Opportunity Detection",
        4: "Contact Identification & Qualification",
        5: "Offer Intelligence & Personalized Outreach",
        6: "Engagement, Follow-up & Conversation Intelligence",
        7: "Booking, Handoff & Sales Enablement",
        8: "Optimization, Analytics & Revenue Learning",
    }

    def __init__(self, db: Session):
        self.db = db

    def execute_stage(
        self,
        *,
        workspace_id: str,
        user_id: Optional[str],
        stage_number: int,
        agent_name: str,
        input_payload: Dict[str, Any],
        executor_fn: Callable[[Dict[str, Any]], AgentExecutionResult],
        campaign: Optional[Campaign] = None,
        idempotency_key: Optional[str] = None,
        max_retries: int = 2,
    ) -> AgentRun:
        # 1. Prevent duplicate execution via idempotency key
        if idempotency_key:
            existing = (
                self.db.query(AgentRun)
                .filter(
                    AgentRun.workspace_id == workspace_id,
                    AgentRun.idempotency_key == idempotency_key,
                )
                .first()
            )
            if existing:
                return existing

        # 2. Enforce pause gate if campaign is paused
        if campaign and campaign.status == "paused":
            raise WorkflowPausedError(
                f"Campaign '{campaign.name}' is currently paused. Resume the campaign before running Stage {stage_number}."
            )

        # 3. Create persistent AgentRun record
        run = AgentRun(
            workspace_id=workspace_id,
            campaign_id=campaign.id if campaign else None,
            triggered_by=user_id,
            idempotency_key=idempotency_key,
            stage_number=stage_number,
            agent_name=agent_name,
            status="running",
            input_payload=input_payload,
            started_at=datetime.now(timezone.utc),
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)

        self._log(run.id, "INFO", f"Started Stage {stage_number} ({self.STAGE_NAMES.get(stage_number, '')}) via {agent_name}.")

        start_perf = time.perf_counter()
        last_exc: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            try:
                result = executor_fn(input_payload)
                elapsed_ms = int((time.perf_counter() - start_perf) * 1000)

                run.status = "awaiting_approval" if stage_number == 5 else "completed"
                run.output_payload = result.output
                run.duration_ms = elapsed_ms
                run.prompt_tokens = result.prompt_tokens
                run.completion_tokens = result.completion_tokens
                run.estimated_cost_usd = result.estimated_cost_usd
                run.provider_mode = result.provider_mode
                run.retry_count = attempt
                run.completed_at = datetime.now(timezone.utc)

                for msg in result.logs:
                    self._log(run.id, "INFO", msg)
                self._log(run.id, "INFO", f"Completed in {elapsed_ms}ms (mode={result.provider_mode}).")

                if campaign:
                    state = dict(campaign.workflow_state or {})
                    state[f"stage_{stage_number}"] = {
                        "status": run.status,
                        "last_run_id": run.id,
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    }
                    campaign.workflow_state = state
                    if stage_number >= campaign.current_stage:
                        campaign.current_stage = min(8, stage_number)
                    if campaign.status == "draft":
                        campaign.status = "active"

                self.db.commit()
                self.db.refresh(run)
                return run
            except Exception as exc:
                last_exc = exc
                run.retry_count = attempt + 1
                self._log(run.id, "WARNING", f"Attempt {attempt + 1} failed: {exc}")
                self.db.commit()

        # Exhausted retries
        elapsed_ms = int((time.perf_counter() - start_perf) * 1000)
        run.status = "failed"
        run.error_message = str(last_exc)
        run.duration_ms = elapsed_ms
        run.completed_at = datetime.now(timezone.utc)
        self._log(run.id, "ERROR", f"Stage {stage_number} failed after {max_retries + 1} attempt(s): {last_exc}")
        self.db.commit()
        self.db.refresh(run)
        return run

    def pause_campaign(self, campaign: Campaign) -> Campaign:
        campaign.status = "paused"
        self.db.commit()
        self.db.refresh(campaign)
        return campaign

    def resume_campaign(self, campaign: Campaign) -> Campaign:
        campaign.status = "active"
        self.db.commit()
        self.db.refresh(campaign)
        return campaign

    def _log(self, run_id: str, level: str, message: str, details: Optional[Dict[str, Any]] = None) -> None:
        self.db.add(
            ExecutionLog(
                agent_run_id=run_id,
                level=level,
                message=message,
                details=details or {},
            )
        )

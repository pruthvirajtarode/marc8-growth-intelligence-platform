from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter


class RevenueOptimizationAgent:
    """Stage 8: Analyzes real stored funnel metrics & actual closed revenue to generate Weekly Growth Intelligence Reports."""

    name = "RevenueOptimizationAgent"
    stage_number = 8

    def __init__(self):
        self.llm = LLMProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        metrics: Dict[str, Any] = payload["metrics"]
        period_label: str = payload.get("period_label") or "Weekly Snapshot"

        companies = metrics.get("companies_discovered", 0)
        leads = metrics.get("qualified_leads", 0)
        sent = metrics.get("outreach_sent", 0)
        replies = metrics.get("replies_received", 0)
        meetings = metrics.get("meetings_confirmed", 0)
        pipeline_val = metrics.get("estimated_pipeline_value", 0.0)
        closed_rev = metrics.get("actual_closed_revenue", 0.0)

        reply_rate = round((replies / sent * 100.0), 1) if sent > 0 else 0.0
        meeting_rate = round((meetings / replies * 100.0), 1) if replies > 0 else 0.0

        recommendations: List[Dict[str, Any]] = []
        if companies == 0:
            recommendations.append(
                {
                    "area": "Stage 3 — Company Research",
                    "priority": "high",
                    "recommendation": "Add or discover target companies aligned with your active ICP to populate the research pipeline.",
                }
            )
        if sent > 0 and reply_rate < 10.0:
            recommendations.append(
                {
                    "area": "Stage 5 — Outreach Personalization",
                    "priority": "high",
                    "recommendation": f"Current reply rate is {reply_rate}%. Tighten ICP exclusion rules and reference specific Stage 3 SEO/website evidence in opening lines.",
                }
            )
        if replies > 0 and meetings == 0:
            recommendations.append(
                {
                    "area": "Stage 6 & 7 — Conversion to Booking",
                    "priority": "medium",
                    "recommendation": "Warm replies have not yet converted into confirmed meetings. Offer explicit calendar slots within 2 hours of positive replies.",
                }
            )
        if closed_rev == 0 and pipeline_val > 0:
            recommendations.append(
                {
                    "area": "Stage 8 — Revenue Attribution",
                    "priority": "medium",
                    "recommendation": f"Estimated pipeline stands at ${pipeline_val:,.2f} with $0.00 closed revenue recorded. Update closed-won outcomes as deals close to enable revenue learning.",
                }
            )
        if not recommendations:
            recommendations.append(
                {
                    "area": "Pipeline Optimization",
                    "priority": "low",
                    "recommendation": "Continue tracking closed-won outcomes against ICP segments and audit findings to refine lead scoring weights.",
                }
            )

        summary = (
            f"Weekly Growth Intelligence Report ({period_label}): "
            f"{companies} companies researched, {leads} qualified leads, {sent} outreach messages sent, "
            f"{replies} replies ({reply_rate}% reply rate), {meetings} confirmed meetings ({meeting_rate}% reply-to-meeting). "
            f"Estimated pipeline: ${pipeline_val:,.2f} | Actual closed revenue: ${closed_rev:,.2f}."
        )
        llm_res = self.llm.generate(
            system_prompt="You are the M.A.R.C.8 Revenue Optimization Agent. Summarize real performance metrics strictly separating estimated pipeline from actual closed revenue.",
            user_prompt=summary,
            fallback_text=summary,
        )

        return AgentExecutionResult(
            agent_name=self.name,
            stage_number=self.stage_number,
            provider_mode=llm_res.mode,
            prompt_tokens=llm_res.prompt_tokens,
            completion_tokens=llm_res.completion_tokens,
            estimated_cost_usd=llm_res.estimated_cost_usd,
            output={
                "period_label": period_label,
                "metrics": {
                    **metrics,
                    "reply_rate_pct": reply_rate,
                    "reply_to_meeting_rate_pct": meeting_rate,
                },
                "recommendations": recommendations,
                "summary": llm_res.data["text"],
            },
            logs=[
                f"Computed Weekly Growth Intelligence Report for {period_label} from actual database records.",
            ],
        )

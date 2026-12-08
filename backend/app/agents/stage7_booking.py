from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter


class BookingHandoffAgent:
    """Stage 7: Generates Sales Handoff Dossiers and meeting preparation briefings."""

    name = "BookingHandoffAgent"
    stage_number = 7

    def __init__(self):
        self.llm = LLMProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        company = payload["company"]
        contact = payload["contact"]
        lead = payload["lead"]
        audit = payload.get("audit") or {}
        messages: List[Dict[str, Any]] = payload.get("messages") or []
        meeting = payload.get("meeting") or {}

        conv_summary = (
            f"{len(messages)} message(s) exchanged. Latest direction: {messages[-1]['direction']}."
            if messages
            else "No prior email thread recorded."
        )
        recommended_service = audit.get("recommended_service", "B2B Growth Strategy")
        challenges = audit.get("challenges", [])
        talking_points = [
            f"Confirm priority around {recommended_service}.",
            f"Review observed evidence gaps: {', '.join(challenges[:2]) if challenges else 'website/SEO conversion audit'}.",
            f"Align with {contact.get('full_name')} ({contact.get('job_title') or 'Decision Maker'}) on timeline, stakeholders, and target ROI.",
        ]

        fallback_briefing = (
            f"Sales Handoff Dossier for {company['name']}\n"
            f"- Primary Contact: {contact.get('full_name')} ({contact.get('job_title') or 'N/A'}) | {contact.get('email') or 'N/A'}\n"
            f"- Lead Score: {lead.get('score', 0)}/100 ({lead.get('qualification_rationale', '')})\n"
            f"- Recommended Service: {recommended_service}\n"
            f"- Conversation Summary: {conv_summary}\n"
            f"- Meeting Status: {meeting.get('status', 'pending_confirmation')}"
        )

        llm_res = self.llm.generate(
            system_prompt="You are the M.A.R.C.8 Sales Enablement & Handoff Agent. Produce a structured, accurate executive briefing.",
            user_prompt=fallback_briefing,
            fallback_text=fallback_briefing,
        )

        return AgentExecutionResult(
            agent_name=self.name,
            stage_number=self.stage_number,
            provider_mode=llm_res.mode,
            prompt_tokens=llm_res.prompt_tokens,
            completion_tokens=llm_res.completion_tokens,
            estimated_cost_usd=llm_res.estimated_cost_usd,
            output={
                "executive_briefing": llm_res.data["text"],
                "prospect_summary": {
                    "company_name": company["name"],
                    "website_url": company.get("website_url"),
                    "industry": company.get("industry"),
                    "contact_name": contact.get("full_name"),
                    "contact_title": contact.get("job_title"),
                    "lead_score": lead.get("score"),
                    "recommended_service": recommended_service,
                },
                "conversation_summary": conv_summary,
                "recommended_talking_points": talking_points,
            },
            logs=[
                f"Generated Sales Handoff Dossier for {company['name']} ({contact.get('full_name')}).",
            ],
        )

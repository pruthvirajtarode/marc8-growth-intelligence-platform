from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter


class OfferOutreachAgent:
    """Stage 5a: Matches company opportunities & audit gaps to the most relevant service offer."""

    name = "OfferOutreachAgent"

    def match_offer(self, campaign_service: str, audit: Dict[str, Any] | None) -> Dict[str, Any]:
        if audit and audit.get("recommended_service"):
            matched = audit["recommended_service"]
            challenges = audit.get("challenges", [])
        else:
            matched = campaign_service or "B2B Growth & Digital Strategy"
            challenges = ["Improving qualified B2B pipeline predictability"]

        mini_audit = (
            f"Company Opportunity Snapshot:\n"
            f"- Recommended Focus: {matched}\n"
            f"- Key Observed Gaps: {'; '.join(challenges[:3])}"
        )
        return {
            "matched_service": matched,
            "mini_audit_summary": mini_audit,
            "key_gaps": challenges[:3],
        }


class CopywritingAgent:
    """Stage 5b: Generates personalized outreach drafts and multi-step follow-up sequences.

    All generated assets default to approval_status='pending_approval' (human-in-the-loop gate).
    """

    name = "CopywritingAgent"
    stage_number = 5

    def __init__(self):
        self.offer_agent = OfferOutreachAgent()
        self.llm = LLMProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        company_name = payload["company_name"]
        contact_name = payload.get("contact_name") or "there"
        contact_title = payload.get("contact_title") or "Leader"
        campaign_service = payload.get("target_service") or "B2B Growth Intelligence"
        audit = payload.get("audit")
        channel = payload.get("channel") or "email"

        offer = self.offer_agent.match_offer(campaign_service, audit)
        first_name = contact_name.split()[0] if contact_name else "there"
        gap_line = offer["key_gaps"][0] if offer["key_gaps"] else "growth conversion opportunities"

        subject = f"Quick observation on {company_name}'s growth funnel ({offer['matched_service']})"
        fallback_body = (
            f"Hi {first_name},\n\n"
            f"While reviewing {company_name}'s public digital footprint, we noticed an actionable opportunity: "
            f"{gap_line}.\n\n"
            f"We help {contact_title}s address this through {offer['matched_service']}, backed by clear evidence "
            f"rather than generic templates.\n\n"
            f"Would you be open to a brief 15-minute walkthrough of the findings we put together for {company_name}?\n\n"
            f"Best regards,\nM.A.R.C.8 Growth Team\n\n"
            f"---\nIf you prefer not to hear from us, reply 'unsubscribe' at any time."
        )

        llm_res = self.llm.generate(
            system_prompt=(
                "You are the M.A.R.C.8 Copywriting Agent for CANVASA. Write concise, evidence-led B2B outreach "
                "without fabricating metrics. NEVER include a 'Subject:' line in the body. NEVER use bracket "
                "placeholders like [Company Name], [Your Name], or [Name] — always use the real names provided "
                "and sign off as 'CANVASA Growth Team'."
            ),
            user_prompt=(
                f"Write a short personalized {channel} message body (no Subject line, no bracket placeholders) "
                f"to {contact_name} ({contact_title}) at {company_name} about {offer['matched_service']} "
                f"referencing: {gap_line}. Sign off as CANVASA Growth Team."
            ),
            fallback_text=fallback_body,
        )

        raw_body = (llm_res.data.get("text") or fallback_body).strip()
        # Strip accidental leading "Subject: ..." line from LLM output
        lines = raw_body.splitlines()
        while lines and lines[0].strip().lower().startswith("subject:"):
            lines.pop(0)
        clean_body = "\n".join(lines).lstrip()
        # Replace any accidental bracket placeholders with real values
        for placeholder, replacement in [
            ("[Company Name]", company_name),
            ("[company name]", company_name),
            ("[Contact Name]", first_name),
            ("[First Name]", first_name),
            ("[Your Name]", "CANVASA Growth Team"),
            ("[Sender Name]", "CANVASA Growth Team"),
            ("[Your Title]", "Growth Intelligence Specialist"),
        ]:
            clean_body = clean_body.replace(placeholder, replacement)

        follow_ups: List[Dict[str, Any]] = [
            {
                "step": 2,
                "delay_days": 3,
                "channel": channel,
                "subject": f"Re: {subject}",
                "body": f"Hi {first_name}, wanted to share the 3-bullet mini-audit we prepared for {company_name} regarding {gap_line}. Happy to send it over if useful.",
            },
            {
                "step": 3,
                "delay_days": 7,
                "channel": channel,
                "subject": f"Closing the loop — {company_name}",
                "body": f"Hi {first_name}, I'll keep this brief — if {offer['matched_service']} isn't a priority this quarter, no worries at all. Let me know if it makes sense to reconnect later.",
            },
        ]

        return AgentExecutionResult(
            agent_name="Stage5_OfferAndCopywriting",
            stage_number=self.stage_number,
            provider_mode=llm_res.mode,
            prompt_tokens=llm_res.prompt_tokens,
            completion_tokens=llm_res.completion_tokens,
            estimated_cost_usd=llm_res.estimated_cost_usd,
            output={
                "channel": channel,
                "matched_service": offer["matched_service"],
                "subject": subject,
                "body": clean_body,
                "mini_audit_summary": offer["mini_audit_summary"],
                "follow_up_sequence": follow_ups,
                "approval_status": "pending_approval",
            },
            logs=[
                f"OfferOutreachAgent matched service '{offer['matched_service']}' for {company_name}.",
                "CopywritingAgent generated personalized draft + 2-step follow-up sequence (awaiting human approval).",
            ],
        )

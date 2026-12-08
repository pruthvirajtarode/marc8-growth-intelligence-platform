from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter


class ConversationIntelligenceAgent:
    """Stage 6: Classifies incoming replies, detects objections, qualifies warm leads, recommends next action."""

    name = "ConversationIntelligenceAgent"
    stage_number = 6

    POSITIVE_SIGNALS = ["interested", "let's talk", "sounds good", "book", "calendar", "demo", "schedule", "send over", "tell me more", "happy to chat"]
    NEGATIVE_SIGNALS = ["unsubscribe", "remove me", "not interested", "stop emailing", "opt out", "no thanks", "do not contact"]
    OBJECTION_KEYWORDS = {
        "budget": ["budget", "expensive", "cost", "pricing", "too much"],
        "timing": ["next quarter", "later", "busy", "not right now", "check back"],
        "existing_vendor": ["already have", "in-house", "current agency", "working with"],
        "authority": ["not the right person", "check with my", "talk to our"],
    }
    OOO_SIGNALS = ["out of office", "ooo", "on vacation", "auto-reply", "away from my desk"]

    def __init__(self):
        self.llm = LLMProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        reply_text = (payload.get("reply_text") or "").strip()
        lower = reply_text.lower()

        detected_objections: List[str] = []
        for obj_type, words in self.OBJECTION_KEYWORDS.items():
            if any(w in lower for w in words):
                detected_objections.append(obj_type)

        if any(s in lower for s in self.NEGATIVE_SIGNALS):
            classification = "negative"
            conv_status = "closed_negative"
            lead_status = "disqualified"
            recommended = "Respect opt-out immediately, add contact to suppression list, and cease further outreach."
        elif any(s in lower for s in self.OOO_SIGNALS):
            classification = "out_of_office"
            conv_status = "open"
            lead_status = "contacted"
            recommended = "Pause follow-up sequence and reschedule next touchpoint after return date."
        elif any(s in lower for s in self.POSITIVE_SIGNALS):
            classification = "positive_interest"
            conv_status = "qualified"
            lead_status = "warm"
            recommended = "Prospect expressed positive interest. Offer available calendar slots and prepare Stage 7 sales handoff dossier."
        elif detected_objections:
            classification = "objection"
            conv_status = "objection"
            lead_status = "contacted"
            recommended = f"Address detected objection(s) ({', '.join(detected_objections)}) with concise evidence-based follow-up."
        else:
            classification = "question"
            conv_status = "warm"
            lead_status = "warm"
            recommended = "Respond directly to the prospect's inquiry with supporting research evidence and suggest a short discovery call."

        llm_res = self.llm.generate(
            system_prompt="You are the M.A.R.C.8 Conversation Intelligence Agent. Suggest a concise next-step guidance note.",
            user_prompt=f"Reply: {reply_text}\nClassification: {classification}\nObjections: {detected_objections}",
            fallback_text=recommended,
        )

        return AgentExecutionResult(
            agent_name=self.name,
            stage_number=self.stage_number,
            provider_mode=llm_res.mode,
            prompt_tokens=llm_res.prompt_tokens,
            completion_tokens=llm_res.completion_tokens,
            estimated_cost_usd=llm_res.estimated_cost_usd,
            output={
                "classification": classification,
                "conversation_status": conv_status,
                "recommended_lead_status": lead_status,
                "detected_objections": detected_objections,
                "recommended_next_action": llm_res.data["text"],
                "should_suppress": classification == "negative",
            },
            logs=[
                f"Classified inbound reply as '{classification}' (objections={detected_objections}).",
            ],
        )

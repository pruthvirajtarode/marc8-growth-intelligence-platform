import re
from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter


class ICPAgent:
    """Stage 2: Audience & ICP Architecture — parses natural-language or structured ICP inputs."""

    name = "ICPAgent"
    stage_number = 2

    def __init__(self):
        self.llm = LLMProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        nl_input = (payload.get("natural_language_input") or "").strip()
        industries = payload.get("industries") or []
        geographies = payload.get("geographies") or []
        size_min = payload.get("company_size_min")
        size_max = payload.get("company_size_max")
        roles = payload.get("decision_maker_roles") or []

        # Extract hints from natural-language ICP input when provided
        if nl_input:
            size_match = re.search(r"(\d+)\s*(?:-|to)\s*(\d+)\s*(?:employees|staff|people|fte)?", nl_input, re.I)
            if size_match and not size_min and not size_max:
                size_min = int(size_match.group(1))
                size_max = int(size_match.group(2))
            if not industries:
                for kw in ["SaaS", "FinTech", "Healthcare", "Manufacturing", "Logistics", "E-commerce", "Cybersecurity", "AI"]:
                    if kw.lower() in nl_input.lower():
                        industries.append(kw)
            if not geographies:
                for geo in ["United States", "North America", "UK", "Europe", "India", "APAC", "Canada", "Australia"]:
                    if geo.lower() in nl_input.lower():
                        geographies.append(geo)
            if not roles:
                for role in ["VP of Marketing", "CMO", "Head of Growth", "CRO", "VP of Sales", "Founder", "CEO", "CTO"]:
                    if role.lower() in nl_input.lower():
                        roles.append(role)

        if not industries:
            industries = [payload.get("default_industry") or "B2B SaaS"]
        if not geographies:
            geographies = [payload.get("default_geography") or "North America"]
        if not roles:
            roles = ["VP of Marketing", "Head of Growth", "Chief Revenue Officer"]
        size_min = size_min or 25
        size_max = size_max or 500

        positive_criteria: List[str] = payload.get("positive_criteria") or [
            f"Active B2B company in {', '.join(industries)}",
            f"Headcount between {size_min} and {size_max} employees",
            "Public website with identifiable lead-generation or SEO optimization opportunity",
            "Active hiring or product expansion signals",
        ]
        negative_criteria: List[str] = payload.get("negative_criteria") or [
            "Pure B2C hobbyist or personal blog sites",
            "Companies without a reachable public web presence",
            "Organizations with fewer than 10 employees unless funded",
        ]
        exclusion_rules: List[str] = payload.get("exclusion_rules") or [
            "Exclude existing customers and active open opportunities",
            "Exclude direct competitors and agencies offering identical services",
            "Exclude suppressed or opted-out domains and contacts",
        ]

        personas = payload.get("personas") or [
            {
                "title": roles[0],
                "department": "Marketing / Growth",
                "seniority": "Executive / VP",
                "pain_points": [
                    "High customer acquisition cost and inconsistent pipeline quality",
                    "Manual prospect research slowing down outbound campaigns",
                ],
                "goals": [
                    "Increase qualified B2B sales meetings",
                    "Improve conversion rates with evidence-backed outreach",
                ],
                "messaging_angle": "Lead with concrete website/SEO findings and measurable pipeline impact.",
            },
            {
                "title": roles[1] if len(roles) > 1 else "VP of Sales",
                "department": "Sales / Revenue",
                "seniority": "Executive / VP",
                "pain_points": [
                    "Sales reps spending too much time on unqualified leads",
                    "Lack of deep prospect context before discovery calls",
                ],
                "goals": [
                    "Receive warm, pre-qualified meetings with full sales briefings",
                    "Shorten enterprise deal cycles",
                ],
                "messaging_angle": "Highlight structured handoff dossiers and higher meeting show rates.",
            },
        ]

        llm_res = self.llm.generate(
            system_prompt="You are the M.A.R.C.8 ICP Architecture Agent. Summarize an ICP positioning brief.",
            user_prompt=f"Industries: {industries}, Geographies: {geographies}, Size: {size_min}-{size_max}, NL: {nl_input}",
            fallback_text=f"ICP targeting {size_min}-{size_max} FTE organizations in {', '.join(industries)} across {', '.join(geographies)}.",
        )

        return AgentExecutionResult(
            agent_name=self.name,
            stage_number=self.stage_number,
            provider_mode=llm_res.mode,
            prompt_tokens=llm_res.prompt_tokens,
            completion_tokens=llm_res.completion_tokens,
            estimated_cost_usd=llm_res.estimated_cost_usd,
            output={
                "name": payload.get("name") or f"{industries[0]} ({geographies[0]}) ICP",
                "natural_language_input": nl_input or None,
                "industries": industries,
                "geographies": geographies,
                "company_size_min": size_min,
                "company_size_max": size_max,
                "revenue_range": payload.get("revenue_range") or "$5M - $50M ARR",
                "decision_maker_roles": roles,
                "positive_criteria": positive_criteria,
                "negative_criteria": negative_criteria,
                "exclusion_rules": exclusion_rules,
                "personas": personas,
                "summary": llm_res.data["text"],
            },
            logs=[
                f"Structured ICP generated for industries={industries}, geographies={geographies}, size={size_min}-{size_max}.",
                f"Generated {len(personas)} buyer personas and {len(exclusion_rules)} exclusion rules.",
            ],
        )

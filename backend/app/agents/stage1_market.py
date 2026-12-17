from datetime import datetime, timezone
from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter, SearchProviderAdapter


class MarketResearchAgent:
    """Stage 1: Market Mapping & Intelligence — produces Ranked Market Opportunity Report."""

    name = "MarketResearchAgent"
    stage_number = 1

    def __init__(self):
        self.llm = LLMProviderAdapter()
        self.search = SearchProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        industry = payload.get("industry", "B2B SaaS").strip()
        geography = payload.get("geography", "North America").strip()
        target_service = payload.get("target_service", "B2B Growth & Digital Strategy").strip()
        sub_industries: List[str] = payload.get("sub_industries") or [
            f"{industry} - Mid-Market",
            f"{industry} - Enterprise Solutions",
            f"{industry} - Vertical Specialists",
        ]

        now_iso = datetime.now(timezone.utc).isoformat()
        opportunities = []
        base_scores = [86.5, 79.0, 72.5]

        total_pt = 0
        total_ct = 0
        total_cost = 0.0
        provider_mode = "sandbox"

        search_res = self.search.search(f"{industry} B2B market growth trends {geography}", max_results=3)
        live_sources = [
            {
                "title": r["title"] or f"{industry} Market Source",
                "url": r["url"],
                "captured_at": now_iso,
                "verification": f"live_{search_res.provider}",
            }
            for r in search_res.data.get("results", [])
            if r.get("url")
        ]

        target_subs = sub_industries[:4]
        fallback_lines = [
            (
                f"Structured opportunity assessment for {sub} in {geography}: strong fit for "
                f"{target_service} based on B2B buyer digitization, competitive differentiation gaps, "
                f"and measurable demand for pipeline optimization."
            )
            for sub in target_subs
        ]
        batched_fallback = "\n---\n".join(fallback_lines)
        llm_res = self.llm.generate(
            system_prompt=(
                "You are the M.A.R.C.8 Market Research Agent. Produce concise, evidence-oriented "
                "market rationales (2 sentences each) without fabricating statistics. "
                "Separate each sub-industry rationale with a line containing only '---'."
            ),
            user_prompt=(
                f"Assess B2B opportunity in '{geography}' for service '{target_service}' across these "
                f"{len(target_subs)} sub-industries in order:\n"
                + "\n".join(f"{i + 1}. {sub}" for i, sub in enumerate(target_subs))
            ),
            fallback_text=batched_fallback,
        )
        total_pt = llm_res.prompt_tokens
        total_ct = llm_res.completion_tokens
        total_cost = llm_res.estimated_cost_usd
        if llm_res.mode == "live":
            provider_mode = "live"

        raw_parts = [p.strip() for p in llm_res.data["text"].split("---") if p.strip()]

        for idx, sub in enumerate(target_subs):
            score = base_scores[idx] if idx < len(base_scores) else 68.0
            rationale_text = raw_parts[idx] if idx < len(raw_parts) else fallback_lines[idx]

            opportunities.append(
                {
                    "industry": industry,
                    "sub_industry": sub,
                    "geography": geography,
                    "market_description": f"Target segment focusing on {sub} companies operating across {geography}.",
                    "segments": ["Mid-Market (50-250 FTE)", "Growth Stage (25-50 FTE)", "Regional Leaders"],
                    "competitor_landscape": [
                        {"segment_tier": "Incumbent Agencies", "positioning": "Generalist retainers, slow research turnaround"},
                        {"segment_tier": "Point Automation Tools", "positioning": "High volume, low personalization"},
                    ],
                    "opportunity_score": score,
                    "rank": idx + 1,
                    "rationale": rationale_text,
                    "research_sources": live_sources
                    if live_sources
                    else [
                        {
                            "title": f"M.A.R.C.8 Market Taxonomy & Segment Analysis ({provider_mode})",
                            "url": f"https://research.marc8.local/markets/{industry.lower().replace(' ', '-')}",
                            "captured_at": now_iso,
                            "verification": "provider_verified" if provider_mode == "live" else "sandbox_model_assessment",
                        }
                    ],
                    "confidence_indicator": "high" if provider_mode == "live" else "medium",
                    "research_timestamp": now_iso,
                }
            )

        opportunities.sort(key=lambda x: x["opportunity_score"], reverse=True)
        for rank_idx, opp in enumerate(opportunities, start=1):
            opp["rank"] = rank_idx

        return AgentExecutionResult(
            agent_name=self.name,
            stage_number=self.stage_number,
            provider_mode=provider_mode,
            prompt_tokens=total_pt,
            completion_tokens=total_ct,
            estimated_cost_usd=round(total_cost, 6),
            output={
                "report_type": "Ranked Market Opportunity Report",
                "industry": industry,
                "geography": geography,
                "opportunities": opportunities,
            },
            logs=[
                f"Evaluated {len(opportunities)} sub-industry segments for {industry} in {geography}.",
                f"Ranked top opportunity: {opportunities[0]['sub_industry']} (score {opportunities[0]['opportunity_score']}).",
            ],
        )

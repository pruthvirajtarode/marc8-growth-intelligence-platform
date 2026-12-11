from datetime import datetime, timezone
from typing import Any, Dict, List
from app.agents.base import AgentExecutionResult
from app.integrations.providers import LLMProviderAdapter, WebsiteAnalyzerAdapter
from app.services.canvasa_catalog import recommend_canvasa_services


class WebsiteAnalystAgent:
    name = "WebsiteAnalystAgent"

    def analyze(self, raw_site: Dict[str, Any], website_url: str) -> Dict[str, Any]:
        issues: List[str] = []
        strengths: List[str] = []
        score = 80.0

        if raw_site.get("verification_status") == "unreachable_or_offline":
            return {
                "score": 45.0,
                "https_enabled": raw_site.get("https_enabled", False),
                "detected_technologies": [],
                "strengths": [],
                "issues": ["Website could not be reached via automated HTTP inspection; manual verification recommended."],
                "verification_status": "unverified_unreachable",
                "source_url": website_url,
            }

        if raw_site.get("https_enabled"):
            strengths.append("HTTPS is enabled on the primary domain.")
        else:
            issues.append("Site does not enforce HTTPS.")
            score -= 15

        if raw_site.get("has_mobile_viewport"):
            strengths.append("Mobile viewport meta tag is configured.")
        else:
            issues.append("Missing responsive mobile viewport meta tag.")
            score -= 12

        if raw_site.get("h1_count", 0) == 1:
            strengths.append("Clear single H1 heading hierarchy detected.")
        elif raw_site.get("h1_count", 0) == 0:
            issues.append("No H1 heading detected on landing page.")
            score -= 10
        else:
            issues.append(f"Multiple H1 headings detected ({raw_site.get('h1_count')}); heading focus can be tightened.")
            score -= 5

        return {
            "score": max(10.0, min(100.0, score)),
            "http_status": raw_site.get("http_status"),
            "https_enabled": raw_site.get("https_enabled", False),
            "detected_technologies": raw_site.get("detected_technologies", []),
            "strengths": strengths,
            "issues": issues,
            "verification_status": "verified_live_http",
            "source_url": website_url,
        }


class SEOAnalystAgent:
    name = "SEOAnalystAgent"

    def analyze(self, raw_site: Dict[str, Any], website_url: str) -> Dict[str, Any]:
        observations: List[str] = []
        gaps: List[str] = []
        score = 82.0

        if raw_site.get("verification_status") == "unreachable_or_offline":
            return {
                "score": 40.0,
                "observations": ["Live HTML crawl was unavailable; SEO findings require direct verification."],
                "gaps": ["Unable to verify title tags, meta descriptions, canonical links, or structured data."],
                "verification_status": "unverified_unreachable",
                "source_url": website_url,
            }

        title_len = raw_site.get("title_length", 0)
        if 25 <= title_len <= 65:
            observations.append(f"Page title length ({title_len} chars) is within optimal search range.")
        else:
            gaps.append(f"Page title length ({title_len} chars) is outside the 25-65 character SEO range.")
            score -= 10

        meta_len = raw_site.get("meta_description_length", 0)
        if 70 <= meta_len <= 165:
            observations.append(f"Meta description present ({meta_len} chars).")
        else:
            gaps.append("Meta description is missing or sub-optimal in length.")
            score -= 12

        if raw_site.get("has_canonical"):
            observations.append("Canonical link tag detected.")
        else:
            gaps.append("Missing canonical link tag.")
            score -= 8

        if raw_site.get("has_structured_data"):
            observations.append("JSON-LD structured data detected.")
        else:
            gaps.append("No JSON-LD structured data (Schema.org) detected on homepage.")
            score -= 10

        if not raw_site.get("has_open_graph"):
            gaps.append("Open Graph social sharing metadata is missing.")
            score -= 6

        return {
            "score": max(10.0, min(100.0, score)),
            "title": raw_site.get("title", ""),
            "meta_description": raw_site.get("meta_description", ""),
            "observations": observations,
            "gaps": gaps,
            "verification_status": "verified_live_http",
            "source_url": website_url,
        }


class CompetitorAnalystAgent:
    name = "CompetitorAnalystAgent"

    def analyze(self, company_name: str, industry: str, website_url: str) -> Dict[str, Any]:
        return {
            "positioning_summary": f"{company_name} competes in {industry or 'B2B services'} where category leaders differentiate via technical SEO depth, proof-driven landing pages, and clear conversion paths.",
            "competitive_gaps": [
                "Opportunity to capture high-intent comparison and category search terms",
                "Clearer vertical case-study positioning against incumbent competitors",
            ],
            "verification_status": "model_analysis",
            "source_url": website_url,
        }


class GrowthSignalAgent:
    name = "GrowthSignalAgent"

    def analyze(self, raw_site: Dict[str, Any], company_name: str, website_url: str) -> List[Dict[str, Any]]:
        now_iso = datetime.now(timezone.utc).isoformat()
        signals: List[Dict[str, Any]] = []
        techs = raw_site.get("detected_technologies", [])
        if "HubSpot" in techs or "Google Analytics / GTM" in techs:
            signals.append(
                {
                    "signal": "Active marketing analytics / CRM instrumentation detected",
                    "evidence": f"Detected technologies: {', '.join(techs)}",
                    "source_url": website_url,
                    "captured_at": now_iso,
                    "confidence": "high",
                }
            )
        else:
            signals.append(
                {
                    "signal": "Marketing attribution & conversion tracking opportunity",
                    "evidence": f"No major analytics/CRM tag detected on {website_url} during public HTML check.",
                    "source_url": website_url,
                    "captured_at": now_iso,
                    "confidence": "medium" if raw_site.get("verification_status") == "verified_live_http" else "low",
                }
            )
        return signals


class OpportunityAnalystAgent:
    """Synthesizes specialist findings into a Prospect Intelligence Report & Recommended Service."""

    name = "OpportunityAnalystAgent"
    stage_number = 3

    def __init__(self):
        self.website_adapter = WebsiteAnalyzerAdapter()
        self.website_agent = WebsiteAnalystAgent()
        self.seo_agent = SEOAnalystAgent()
        self.competitor_agent = CompetitorAnalystAgent()
        self.growth_agent = GrowthSignalAgent()
        self.llm = LLMProviderAdapter()

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        company_name = payload["company_name"]
        website_url = payload["website_url"]
        industry = payload.get("industry") or "B2B"
        target_service = payload.get("target_service") or "B2B Growth & Digital Strategy"

        site_result = self.website_adapter.inspect_url(website_url)
        raw_site = site_result.data
        resolved_url = site_result.source_url or website_url
        now_iso = datetime.now(timezone.utc).isoformat()

        website_findings = self.website_agent.analyze(raw_site, resolved_url)
        seo_findings = self.seo_agent.analyze(raw_site, resolved_url)
        competitor_findings = self.competitor_agent.analyze(company_name, industry, resolved_url)
        growth_signals = self.growth_agent.analyze(raw_site, company_name, resolved_url)

        challenges = list(website_findings.get("issues", [])) + list(seo_findings.get("gaps", []))
        if not challenges:
            challenges = ["Incremental conversion rate and outbound demand-capture optimization opportunity."]

        canvasa_recs = recommend_canvasa_services(
            industry=industry,
            requirements=target_service,
            raw_site=raw_site,
            challenges=challenges,
        )
        top_rec = canvasa_recs[0] if canvasa_recs else None
        if top_rec:
            recommended_service = f"CANVASA [{top_rec['division']} — {top_rec['category_code']}]: {top_rec['service_name']}"
        else:
            recommended_service = f"CANVASA Growth Package ({target_service})"

        opportunities = [
            f"[{r['division']} · {r['category_code']}] {r['service_name']} — {r['rationale']}"
            for r in canvasa_recs[:4]
        ]

        overall_score = round((website_findings["score"] + seo_findings["score"]) / 2.0, 1)
        confidence = "high" if site_result.success else "low"

        fallback_summary = (
            f"Prospect Intelligence Report for {company_name} ({resolved_url}): "
            f"Website score {website_findings['score']}/100, SEO score {seo_findings['score']}/100. "
            f"Identified {len(challenges)} actionable gap(s). Primary recommended CANVASA service: {recommended_service}."
        )
        llm_res = self.llm.generate(
            system_prompt="You are the M.A.R.C.8 Opportunity Analyst. Summarize only verified findings without inventing metrics.",
            user_prompt=f"Company: {company_name}, URL: {resolved_url}, Challenges: {challenges}, Recommended: {recommended_service}",
            fallback_text=fallback_summary,
        )

        evidence_links = [
            {
                "agent": "WebsiteAnalystAgent / SEOAnalystAgent",
                "url": resolved_url,
                "captured_at": now_iso,
                "verification_status": raw_site.get("verification_status", "unverified"),
                "http_status": raw_site.get("http_status"),
            }
        ]

        return AgentExecutionResult(
            agent_name="Stage3_ResearchSuite",
            stage_number=self.stage_number,
            provider_mode="live" if site_result.success else "sandbox",
            prompt_tokens=llm_res.prompt_tokens,
            completion_tokens=llm_res.completion_tokens,
            estimated_cost_usd=llm_res.estimated_cost_usd,
            output={
                "raw_research_record": {
                    "source_url": resolved_url,
                    "raw_data": raw_site,
                    "verification_status": raw_site.get("verification_status", "unverified"),
                    "confidence_score": 0.9 if site_result.success else 0.35,
                    "captured_at": now_iso,
                },
                "detected_technologies": raw_site.get("detected_technologies", []),
                "website_findings": website_findings,
                "seo_findings": seo_findings,
                "competitor_findings": competitor_findings,
                "growth_signals": growth_signals,
                "challenges": challenges,
                "opportunities": opportunities,
                "recommended_service": recommended_service,
                "executive_summary": llm_res.data["text"],
                "evidence_links": evidence_links,
                "overall_score": overall_score,
                "confidence_indicator": confidence,
            },
            logs=[
                f"WebsiteAnalystAgent inspected {resolved_url} (status={raw_site.get('http_status')}, verification={raw_site.get('verification_status')}).",
                f"SEOAnalystAgent scored {seo_findings['score']}/100 with {len(seo_findings.get('gaps', []))} gaps.",
                f"OpportunityAnalystAgent recommended: {recommended_service}.",
            ],
        )

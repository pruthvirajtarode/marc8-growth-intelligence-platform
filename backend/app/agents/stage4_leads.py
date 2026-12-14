from typing import Any, Dict, List, Optional
from app.agents.base import AgentExecutionResult
from app.integrations.providers import ContactDataAdapter


class LeadDiscoveryAgent:
    """Stage 4: Contact Identification, Deduplication, ICP Matching & Lead Scoring.

    Integrity rule: Never fabricate verified contact status. Unverified sandbox
    candidates are explicitly tagged verification_status='unverified'.
    """

    name = "LeadDiscoveryAgent"
    stage_number = 4

    def __init__(self):
        self.contact_adapter = ContactDataAdapter()

    def score_lead(
        self,
        company: Dict[str, Any],
        contact: Dict[str, Any],
        icp: Optional[Dict[str, Any]] = None,
        audit_score: Optional[float] = None,
    ) -> Dict[str, Any]:
        icp_fit = 50.0
        reasons: List[str] = []

        if icp:
            target_industries = [i.lower() for i in icp.get("industries", [])]
            comp_ind = (company.get("industry") or "").lower()
            if comp_ind and any(ti in comp_ind or comp_ind in ti for ti in target_industries):
                icp_fit += 25.0
                reasons.append(f"Industry '{company.get('industry')}' matches ICP.")

            target_geos = [g.lower() for g in icp.get("geographies", [])]
            comp_geo = (company.get("geography") or "").lower()
            if comp_geo and any(tg in comp_geo or comp_geo in tg for tg in target_geos):
                icp_fit += 15.0
                reasons.append(f"Geography '{company.get('geography')}' matches ICP.")

            target_roles = [r.lower() for r in icp.get("decision_maker_roles", [])]
            title = (contact.get("job_title") or "").lower()
            if title and any(tr in title or any(tok in title for tok in tr.split()) for tr in target_roles):
                icp_fit += 10.0
                reasons.append(f"Decision-maker title '{contact.get('job_title')}' aligns with ICP persona.")
        else:
            reasons.append("Scored using baseline B2B qualification rubric (no ICP linked).")

        icp_fit = min(100.0, icp_fit)

        # Lower audit score => higher opportunity signal for our services
        if audit_score is not None:
            signal_strength = max(40.0, min(95.0, 120.0 - audit_score))
            reasons.append(f"Prospect intelligence audit indicates measurable service opportunity (signal={signal_strength:.1f}).")
        else:
            signal_strength = 60.0

        verif = contact.get("verification_status", "unverified")
        if verif == "verified":
            contact_quality = 95.0
            reasons.append("Business contact email is verified.")
        elif contact.get("email"):
            contact_quality = 65.0
            reasons.append("Business email present; verification status is unverified (requires verification before live send).")
        else:
            contact_quality = 35.0
            reasons.append("Missing direct email address.")

        total = round(icp_fit * 0.45 + signal_strength * 0.35 + contact_quality * 0.20, 1)
        return {
            "icp_fit_score": round(icp_fit, 1),
            "signal_strength_score": round(signal_strength, 1),
            "contact_quality_score": round(contact_quality, 1),
            "total_score": total,
            "icp_match_percentage": round(icp_fit, 1),
            "qualification_rationale": " ".join(reasons),
            "status": "qualified" if total >= 65.0 else "new",
        }

    def run(self, payload: Dict[str, Any]) -> AgentExecutionResult:
        company = payload["company"]
        icp = payload.get("icp")
        audit_score = payload.get("audit_score")
        existing_contacts: List[Dict[str, Any]] = payload.get("contacts") or []

        candidates = list(existing_contacts)
        provider_mode = "sandbox"
        if not candidates and company.get("domain"):
            live_res = self.contact_adapter.discover_by_domain(company["domain"], limit=5)
            if live_res.mode == "live" and live_res.data.get("contacts"):
                candidates.extend(live_res.data["contacts"])
                provider_mode = "live"

        if not candidates:
            # Generate a clearly marked unverified role placeholder candidate in sandbox mode
            # so operators can supply/enrich real verified contacts before outreach.
            target_roles = (icp or {}).get("decision_maker_roles") or ["VP of Marketing"]
            primary_role = target_roles[0]
            domain = company.get("domain", "example.com")
            candidates.append(
                {
                    "full_name": f"{primary_role} — {company['name']}",
                    "job_title": primary_role,
                    "department": "Marketing / Growth",
                    "email": f"growth@{domain}",
                    "source_provider": "sandbox_role_discovery",
                    "source_url": company.get("website_url"),
                    "verification_status": "unverified",
                }
            )

        scored = []
        for c in candidates:
            sc = self.score_lead(company, c, icp, audit_score)
            scored.append({"contact": c, "scoring": sc})

        return AgentExecutionResult(
            agent_name=self.name,
            stage_number=self.stage_number,
            provider_mode=provider_mode,
            output={"scored_leads": scored},
            logs=[
                f"Evaluated {len(scored)} contact(s) for {company['name']}.",
                "Verification integrity enforced: no unverified emails marked verified.",
            ],
        )

import re
import smtplib
import uuid
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, List, Optional
import httpx
from bs4 import BeautifulSoup
from app.core.config import get_settings
from app.integrations.base import AdapterResult


class LLMProviderAdapter:
    """Routes LLM calls to Gemini, Groq, OpenRouter, or OpenAI (auto-detected if key is set), else sandbox."""

    def __init__(self):
        self.settings = get_settings()

    def _active_provider(self) -> str:
        s = self.settings
        pref = (s.LLM_PROVIDER or "").lower()
        if pref == "gemini" and s.GEMINI_API_KEY:
            return "gemini"
        if pref == "groq" and s.GROQ_API_KEY:
            return "groq"
        if pref == "openrouter" and s.OPENROUTER_API_KEY:
            return "openrouter"
        if pref == "openai" and s.OPENAI_API_KEY:
            return "openai"
        # Auto-detect if user pasted any key directly in Vercel env vars without changing LLM_PROVIDER
        if s.GEMINI_API_KEY:
            return "gemini"
        if s.GROQ_API_KEY:
            return "groq"
        if s.OPENROUTER_API_KEY:
            return "openrouter"
        if s.OPENAI_API_KEY:
            return "openai"
        return "sandbox"

    def is_live(self) -> bool:
        return self._active_provider() != "sandbox"

    def _call_openai_compat(
        self, url: str, api_key: str, model: str, provider_tag: str, system_prompt: str, user_prompt: str, fallback_text: str, prompt_tokens: int
    ) -> AdapterResult:
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(
                    url,
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.3,
                    },
                )
                resp.raise_for_status()
                body = resp.json()
                text = body["choices"][0]["message"]["content"]
                usage = body.get("usage", {})
                pt = usage.get("prompt_tokens", prompt_tokens)
                ct = usage.get("completion_tokens", max(1, len(text) // 4))
                return AdapterResult(
                    provider=f"{provider_tag}:{model}",
                    mode="live",
                    data={"text": text},
                    prompt_tokens=pt,
                    completion_tokens=ct,
                    estimated_cost_usd=0.0 if provider_tag in ("groq", "openrouter") else round((pt * 0.00015 + ct * 0.0006) / 1000, 6),
                )
        except Exception as exc:
            return AdapterResult(
                provider=f"{provider_tag}:{model}",
                mode="sandbox",
                success=True,
                data={"text": fallback_text, "fallback_reason": str(exc)},
                prompt_tokens=prompt_tokens,
                completion_tokens=max(1, len(fallback_text) // 4),
                estimated_cost_usd=0.0,
            )

    def generate(self, system_prompt: str, user_prompt: str, fallback_text: str) -> AdapterResult:
        prompt_tokens = max(1, (len(system_prompt) + len(user_prompt)) // 4)
        active = self._active_provider()

        if active == "gemini":
            try:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.GEMINI_MODEL}:generateContent?key={self.settings.GEMINI_API_KEY}"
                )
                with httpx.Client(timeout=20.0) as client:
                    resp = client.post(
                        url,
                        json={"contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}]},
                    )
                    resp.raise_for_status()
                    body = resp.json()
                    text = body["candidates"][0]["content"]["parts"][0]["text"]
                    ct = max(1, len(text) // 4)
                    return AdapterResult(
                        provider=f"gemini:{self.settings.GEMINI_MODEL}",
                        mode="live",
                        data={"text": text},
                        prompt_tokens=prompt_tokens,
                        completion_tokens=ct,
                        estimated_cost_usd=0.0,
                    )
            except Exception as exc:
                return AdapterResult(
                    provider=f"gemini:{self.settings.GEMINI_MODEL}",
                    mode="sandbox",
                    success=True,
                    data={"text": fallback_text, "fallback_reason": str(exc)},
                    prompt_tokens=prompt_tokens,
                    completion_tokens=max(1, len(fallback_text) // 4),
                    estimated_cost_usd=0.0,
                )

        if active == "groq":
            return self._call_openai_compat(
                "https://api.groq.com/openai/v1/chat/completions",
                self.settings.GROQ_API_KEY,
                self.settings.GROQ_MODEL,
                "groq",
                system_prompt,
                user_prompt,
                fallback_text,
                prompt_tokens,
            )

        if active == "openrouter":
            return self._call_openai_compat(
                "https://openrouter.ai/api/v1/chat/completions",
                self.settings.OPENROUTER_API_KEY,
                self.settings.OPENROUTER_MODEL,
                "openrouter",
                system_prompt,
                user_prompt,
                fallback_text,
                prompt_tokens,
            )

        if active == "openai":
            return self._call_openai_compat(
                "https://api.openai.com/v1/chat/completions",
                self.settings.OPENAI_API_KEY,
                self.settings.OPENAI_MODEL,
                "openai",
                system_prompt,
                user_prompt,
                fallback_text,
                prompt_tokens,
            )

        ct = max(1, len(fallback_text) // 4)
        return AdapterResult(
            provider="sandbox_deterministic",
            mode="sandbox",
            data={"text": fallback_text},
            prompt_tokens=prompt_tokens,
            completion_tokens=ct,
            estimated_cost_usd=0.0,
        )


class SearchProviderAdapter:
    """Live web & market search via Tavily, Serper, Brave, or self-hosted FreeSearch."""

    def __init__(self):
        self.settings = get_settings()

    def search(self, query: str, max_results: int = 5) -> AdapterResult:
        s = self.settings
        tavily_key = s.TAVILY_API_KEY or (s.SEARCH_API_KEY if s.SEARCH_PROVIDER == "tavily" else "")
        serper_key = s.SERPER_API_KEY or (s.SEARCH_API_KEY if s.SEARCH_PROVIDER == "serper" else "")

        if tavily_key:
            try:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.post(
                        "https://api.tavily.com/search",
                        json={"api_key": tavily_key, "query": query, "max_results": max_results},
                    )
                    resp.raise_for_status()
                    results = [
                        {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")[:240]}
                        for r in resp.json().get("results", [])[:max_results]
                    ]
                    return AdapterResult(provider="tavily", mode="live", success=True, data={"results": results})
            except Exception as exc:
                return AdapterResult(provider="tavily", mode="sandbox", success=False, error=str(exc), data={"results": []})

        if serper_key:
            try:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.post(
                        "https://google.serper.dev/search",
                        headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
                        json={"q": query, "num": max_results},
                    )
                    resp.raise_for_status()
                    results = [
                        {"title": r.get("title", ""), "url": r.get("link", ""), "snippet": r.get("snippet", "")[:240]}
                        for r in resp.json().get("organic", [])[:max_results]
                    ]
                    return AdapterResult(provider="serper", mode="live", success=True, data={"results": results})
            except Exception as exc:
                return AdapterResult(provider="serper", mode="sandbox", success=False, error=str(exc), data={"results": []})

        return AdapterResult(provider="search_sandbox", mode="sandbox", success=True, data={"results": []})


class ContactDataAdapter:
    """Decision-maker discovery & email verification via Hunter.io or Prospeo (free tiers supported)."""

    def __init__(self):
        self.settings = get_settings()

    def discover_by_domain(self, domain: str, limit: int = 5) -> AdapterResult:
        s = self.settings
        hunter_key = s.HUNTER_API_KEY or (s.DATA_PROVIDER_API_KEY if s.DATA_PROVIDER == "hunter" else "")
        apollo_key = s.APOLLO_API_KEY or (s.DATA_PROVIDER_API_KEY if s.DATA_PROVIDER == "apollo" else "")
        prospeo_key = s.PROSPEO_API_KEY or (s.DATA_PROVIDER_API_KEY if s.DATA_PROVIDER == "prospeo" else "")

        if apollo_key and (s.DATA_PROVIDER == "apollo" or not hunter_key):
            try:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.post(
                        "https://api.apollo.io/api/v1/mixed_people/search",
                        headers={"X-Api-Key": apollo_key, "Content-Type": "application/json"},
                        json={"q_organization_domains": domain, "per_page": limit},
                    )
                    resp.raise_for_status()
                    people = resp.json().get("people", [])
                    contacts = [
                        {
                            "full_name": p.get("name") or f"{p.get('first_name') or ''} {p.get('last_name') or ''}".strip() or "Decision Maker",
                            "job_title": p.get("title") or "Decision Maker",
                            "department": (p.get("departments") or ["Business"])[0],
                            "email": p.get("email"),
                            "linkedin_url": p.get("linkedin_url"),
                            "source_provider": "apollo.io",
                            "source_url": f"https://{domain}",
                            "verification_status": "verified" if p.get("email_status") == "verified" else "unverified",
                        }
                        for p in people[:limit]
                    ]
                    return AdapterResult(provider="apollo.io", mode="live", success=True, data={"contacts": contacts})
            except Exception as exc:
                return AdapterResult(provider="apollo.io", mode="sandbox", success=False, error=str(exc), data={"contacts": []})

        if hunter_key:
            try:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.get(
                        "https://api.hunter.io/v2/domain-search",
                        params={"domain": domain, "api_key": hunter_key, "limit": limit},
                    )
                    resp.raise_for_status()
                    emails = resp.json().get("data", {}).get("emails", [])
                    contacts = []
                    for e in emails[:limit]:
                        full_name = f"{e.get('first_name') or ''} {e.get('last_name') or ''}".strip() or e.get("value", "").split("@")[0]
                        verif = e.get("verification", {}).get("status", "unverified")
                        contacts.append(
                            {
                                "full_name": full_name,
                                "job_title": e.get("position") or "Decision Maker",
                                "department": e.get("department") or "Business",
                                "email": e.get("value"),
                                "linkedin_url": e.get("linkedin"),
                                "source_provider": "hunter.io",
                                "source_url": f"https://{domain}",
                                "verification_status": "verified" if verif == "valid" else "unverified",
                            }
                        )
                    return AdapterResult(provider="hunter.io", mode="live", success=True, data={"contacts": contacts})
            except Exception as exc:
                return AdapterResult(provider="hunter.io", mode="sandbox", success=False, error=str(exc), data={"contacts": []})

        if prospeo_key:
            try:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.post(
                        "https://api.prospeo.io/domain-search",
                        headers={"X-KEY": prospeo_key, "Content-Type": "application/json"},
                        json={"company": domain, "limit": limit},
                    )
                    resp.raise_for_status()
                    emails = resp.json().get("response", {}).get("email_list", [])
                    contacts = [
                        {
                            "full_name": f"{e.get('first_name') or ''} {e.get('last_name') or ''}".strip() or e.get("email", "").split("@")[0],
                            "job_title": e.get("title") or "Decision Maker",
                            "department": "Business",
                            "email": e.get("email"),
                            "source_provider": "prospeo",
                            "source_url": f"https://{domain}",
                            "verification_status": "verified" if e.get("verification", {}).get("status") == "VALID" else "unverified",
                        }
                        for e in emails[:limit]
                    ]
                    return AdapterResult(provider="prospeo", mode="live", success=True, data={"contacts": contacts})
            except Exception as exc:
                return AdapterResult(provider="prospeo", mode="sandbox", success=False, error=str(exc), data={"contacts": []})

        return AdapterResult(provider="contact_sandbox", mode="sandbox", success=True, data={"contacts": []})

    def verify_email(self, email: str) -> AdapterResult:
        """Live email deliverability verification via Hunter.io Email Verifier API (MX + SMTP + public sources)."""
        s = self.settings
        hunter_key = s.HUNTER_API_KEY or (s.DATA_PROVIDER_API_KEY if s.DATA_PROVIDER == "hunter" else "")
        if hunter_key and email:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.get(
                        "https://api.hunter.io/v2/email-verifier",
                        params={"email": email.strip().lower(), "api_key": hunter_key},
                    )
                    resp.raise_for_status()
                    d = resp.json().get("data", {})
                    raw_status = (d.get("status") or "unknown").lower()
                    if raw_status == "valid":
                        mapped = "verified"
                    elif raw_status in ("accept_all", "webmail"):
                        mapped = "risky"
                    elif raw_status == "invalid":
                        mapped = "invalid"
                    else:
                        mapped = "unverified"
                    return AdapterResult(
                        provider="hunter.io",
                        mode="live",
                        success=True,
                        data={
                            "email": email.strip().lower(),
                            "verification_status": mapped,
                            "hunter_status": raw_status,
                            "score": d.get("score"),
                            "mx_records": d.get("mx_records"),
                            "smtp_server": d.get("smtp_server"),
                            "smtp_check": d.get("smtp_check"),
                            "accept_all": d.get("accept_all"),
                            "disposable": d.get("disposable"),
                            "webmail": d.get("webmail"),
                            "sources": [
                                {"domain": src.get("domain"), "uri": src.get("uri"), "extracted_on": src.get("extracted_on")}
                                for src in (d.get("sources") or [])[:5]
                            ],
                        },
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="hunter.io",
                    mode="sandbox",
                    success=False,
                    error=str(exc),
                    data={"email": email, "verification_status": "unverified"},
                )
        return AdapterResult(
            provider="verification_sandbox",
            mode="sandbox",
            success=True,
            data={"email": email, "verification_status": "unverified", "note": "Configure HUNTER_API_KEY for live SMTP/MX verification."},
        )


class WebsiteAnalyzerAdapter:
    """Safely fetches and inspects public company websites with strict timeouts."""

    TECH_SIGNATURES = {
        "React": ["react", "_next", "__NEXT_DATA__"],
        "WordPress": ["wp-content", "wp-includes"],
        "Shopify": ["cdn.shopify.com", "shopify"],
        "HubSpot": ["js.hs-scripts.com", "hubspot"],
        "Google Analytics / GTM": ["googletagmanager.com", "gtag(", "google-analytics"],
        "Cloudflare": ["cloudflare", "cf-ray"],
        "Tailwind CSS": ["tailwind"],
        "Stripe": ["js.stripe.com"],
    }

    def inspect_url(self, url: str) -> AdapterResult:
        normalized = url if url.startswith(("http://", "https://")) else f"https://{url}"
        try:
            with httpx.Client(
                timeout=6.0,
                follow_redirects=True,
                headers={"User-Agent": "MARC8-ResearchBot/1.0 (+public-website-audit)"},
            ) as client:
                resp = client.get(normalized)
                html = resp.text[:150000]
                soup = BeautifulSoup(html, "html.parser")
                title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
                meta_desc_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
                meta_desc = (meta_desc_tag.get("content") or "").strip() if meta_desc_tag else ""
                h1_tags = [h.get_text(" ", strip=True) for h in soup.find_all("h1")[:5]]
                canonical = bool(soup.find("link", rel="canonical"))
                has_viewport = bool(soup.find("meta", attrs={"name": re.compile("^viewport$", re.I)}))
                has_og = bool(soup.find("meta", attrs={"property": re.compile("^og:", re.I)}))
                has_schema = bool(soup.find("script", attrs={"type": "application/ld+json"}))
                lower_html = html.lower()
                detected_tech = [
                    tech
                    for tech, sigs in self.TECH_SIGNATURES.items()
                    if any(sig.lower() in lower_html for sig in sigs)
                ]
                return AdapterResult(
                    provider="website_analyzer_http",
                    mode="live",
                    success=True,
                    source_url=str(resp.url),
                    data={
                        "http_status": resp.status_code,
                        "https_enabled": str(resp.url).startswith("https://"),
                        "title": title,
                        "title_length": len(title),
                        "meta_description": meta_desc,
                        "meta_description_length": len(meta_desc),
                        "h1_count": len(h1_tags),
                        "h1_samples": h1_tags,
                        "has_canonical": canonical,
                        "has_mobile_viewport": has_viewport,
                        "has_open_graph": has_og,
                        "has_structured_data": has_schema,
                        "detected_technologies": detected_tech,
                        "verification_status": "verified_live_http",
                    },
                )
        except Exception as exc:
            return AdapterResult(
                provider="website_analyzer_http",
                mode="sandbox",
                success=False,
                source_url=normalized,
                error=str(exc),
                data={
                    "http_status": None,
                    "https_enabled": normalized.startswith("https://"),
                    "title": "",
                    "title_length": 0,
                    "meta_description": "",
                    "meta_description_length": 0,
                    "h1_count": 0,
                    "h1_samples": [],
                    "has_canonical": False,
                    "has_mobile_viewport": False,
                    "has_open_graph": False,
                    "has_structured_data": False,
                    "detected_technologies": [],
                    "verification_status": "unreachable_or_offline",
                },
            )


class EmailDeliveryAdapter:
    """Sends approved outreach via Resend, Brevo, SendGrid, SMTP (Mailtrap/SMTP2GO), or Sandbox."""

    def __init__(self):
        self.settings = get_settings()

    def send_email(
        self, to_email: str, subject: str, body: str, unsubscribe_url: Optional[str] = None
    ) -> AdapterResult:
        s = self.settings
        resend_key = s.RESEND_API_KEY or (s.EMAIL_API_KEY if s.EMAIL_PROVIDER == "resend" else "")
        brevo_key = s.BREVO_API_KEY or (s.EMAIL_API_KEY if s.EMAIL_PROVIDER == "brevo" else "")

        if resend_key:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://api.resend.com/emails",
                        headers={"Authorization": f"Bearer {resend_key}", "Content-Type": "application/json"},
                        json={
                            "from": s.EMAIL_FROM_ADDRESS or "onboarding@resend.dev",
                            "to": [to_email],
                            "subject": subject,
                            "text": body,
                        },
                    )
                    resp.raise_for_status()
                    msg_id = resp.json().get("id", f"resend-{uuid.uuid4().hex[:12]}")
                    return AdapterResult(
                        provider="resend",
                        mode="live",
                        success=True,
                        data={"message_id": msg_id, "delivery_status": "sent_live"},
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="resend",
                    mode="live",
                    success=False,
                    error=str(exc),
                    data={"delivery_status": "failed"},
                )

        if brevo_key:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://api.brevo.com/v3/smtp/email",
                        headers={"api-key": brevo_key, "Content-Type": "application/json"},
                        json={
                            "sender": {"email": s.EMAIL_FROM_ADDRESS, "name": "M.A.R.C.8"},
                            "to": [{"email": to_email}],
                            "subject": subject,
                            "textContent": body,
                        },
                    )
                    resp.raise_for_status()
                    msg_id = resp.json().get("messageId", f"brevo-{uuid.uuid4().hex[:12]}")
                    return AdapterResult(
                        provider="brevo",
                        mode="live",
                        success=True,
                        data={"message_id": msg_id, "delivery_status": "sent_live"},
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="brevo",
                    mode="live",
                    success=False,
                    error=str(exc),
                    data={"delivery_status": "failed"},
                )

        if s.EMAIL_PROVIDER == "sendgrid" and s.EMAIL_API_KEY:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://api.sendgrid.com/v3/mail/send",
                        headers={"Authorization": f"Bearer {s.EMAIL_API_KEY}"},
                        json={
                            "personalizations": [{"to": [{"email": to_email}]}],
                            "from": {"email": s.EMAIL_FROM_ADDRESS},
                            "subject": subject,
                            "content": [{"type": "text/plain", "value": body}],
                        },
                    )
                    resp.raise_for_status()
                    msg_id = resp.headers.get("X-Message-Id", f"sg-{uuid.uuid4().hex[:12]}")
                    return AdapterResult(
                        provider="sendgrid",
                        mode="live",
                        success=True,
                        data={"message_id": msg_id, "delivery_status": "sent_live"},
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="sendgrid",
                    mode="live",
                    success=False,
                    error=str(exc),
                    data={"delivery_status": "failed"},
                )

        if s.SMTP_HOST and s.SMTP_USER and s.SMTP_PASSWORD:
            try:
                msg = EmailMessage()
                msg["Subject"] = subject
                msg["From"] = s.EMAIL_FROM_ADDRESS
                msg["To"] = to_email
                msg.set_content(body)
                with smtplib.SMTP(s.SMTP_HOST, s.SMTP_PORT, timeout=15) as server:
                    server.starttls()
                    server.login(s.SMTP_USER, s.SMTP_PASSWORD)
                    server.send_message(msg)
                return AdapterResult(
                    provider="smtp",
                    mode="live",
                    success=True,
                    data={"message_id": f"smtp-{uuid.uuid4().hex[:12]}", "delivery_status": "sent_live"},
                )
            except Exception as exc:
                return AdapterResult(
                    provider="smtp",
                    mode="live",
                    success=False,
                    error=str(exc),
                    data={"delivery_status": "failed"},
                )

        return AdapterResult(
            provider="email_sandbox",
            mode="sandbox",
            success=True,
            data={
                "message_id": f"sandbox-msg-{uuid.uuid4().hex[:12]}",
                "delivery_status": "sent_sandbox",
                "to": to_email,
                "unsubscribe_header": unsubscribe_url or "List-Unsubscribe: <mailto:optout@marc8.io>",
            },
        )


class CRMAdapter:
    """Adapter for HubSpot Free, Zoho CRM Free, and Salesforce CRM sync."""

    def __init__(self):
        self.settings = get_settings()

    def sync_handoff(self, provider: str, payload: Dict[str, Any]) -> AdapterResult:
        if provider == "hubspot" and self.settings.HUBSPOT_API_KEY:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://api.hubapi.com/crm/v3/objects/deals",
                        headers={"Authorization": f"Bearer {self.settings.HUBSPOT_API_KEY}"},
                        json={"properties": {"dealname": payload.get("title", "M.A.R.C.8 Opportunity")}},
                    )
                    resp.raise_for_status()
                    record_id = resp.json().get("id")
                    return AdapterResult(
                        provider="hubspot",
                        mode="live",
                        success=True,
                        data={"crm_record_id": str(record_id), "crm_sync_status": "synced_live"},
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="hubspot",
                    mode="live",
                    success=False,
                    error=str(exc),
                    data={"crm_sync_status": "failed"},
                )

        if provider == "zoho" and self.settings.ZOHO_API_KEY:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        f"{self.settings.ZOHO_API_DOMAIN}/crm/v2/Deals",
                        headers={"Authorization": f"Zoho-oauthtoken {self.settings.ZOHO_API_KEY}"},
                        json={"data": [{"Deal_Name": payload.get("title", "M.A.R.C.8 Opportunity"), "Stage": "Qualification"}]},
                    )
                    resp.raise_for_status()
                    record_id = resp.json().get("data", [{}])[0].get("details", {}).get("id", f"zoho-{uuid.uuid4().hex[:8]}")
                    return AdapterResult(
                        provider="zoho",
                        mode="live",
                        success=True,
                        data={"crm_record_id": str(record_id), "crm_sync_status": "synced_live"},
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="zoho",
                    mode="live",
                    success=False,
                    error=str(exc),
                    data={"crm_sync_status": "failed"},
                )

        return AdapterResult(
            provider=provider or "sandbox",
            mode="sandbox",
            success=True,
            data={
                "crm_record_id": f"sandbox-crm-{uuid.uuid4().hex[:10]}",
                "crm_sync_status": "synced_sandbox",
                "note": "CRM credentials not configured; recorded in sandbox mode.",
            },
        )


class CalendarAdapter:
    """Adapter for Google Calendar API & Microsoft Outlook Graph API."""

    def __init__(self):
        self.settings = get_settings()

    def get_available_slots(self, days_ahead: int = 5) -> List[Dict[str, str]]:
        now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        slots: List[Dict[str, str]] = []
        for day_offset in range(1, min(days_ahead, 7) + 1):
            day = now + timedelta(days=day_offset)
            if day.weekday() >= 5:
                continue
            for hour in (14, 16, 18):
                start = day.replace(hour=hour)
                end = start + timedelta(minutes=30)
                slots.append({"start": start.isoformat(), "end": end.isoformat(), "timezone": "UTC"})
        return slots[:9]

    def book_meeting(
        self,
        provider: str,
        title: str,
        start: datetime,
        end: datetime,
        attendee_email: str,
        simulate_provider_confirmation: bool = False,
    ) -> AdapterResult:
        if provider == "google_calendar" and self.settings.GOOGLE_CALENDAR_ACCESS_TOKEN:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
                        headers={"Authorization": f"Bearer {self.settings.GOOGLE_CALENDAR_ACCESS_TOKEN}"},
                        json={
                            "summary": title,
                            "start": {"dateTime": start.isoformat()},
                            "end": {"dateTime": end.isoformat()},
                            "attendees": [{"email": attendee_email}],
                        },
                    )
                    resp.raise_for_status()
                    ev = resp.json()
                    return AdapterResult(
                        provider="google_calendar",
                        mode="live",
                        success=True,
                        data={
                            "provider_event_id": ev.get("id"),
                            "meeting_link": ev.get("hangoutLink") or ev.get("htmlLink"),
                            "provider_confirmed": True,
                            "status": "confirmed",
                        },
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="google_calendar",
                    mode="sandbox",
                    success=False,
                    error=str(exc),
                    data={"provider_confirmed": False, "status": "pending_confirmation"},
                )

        if provider == "microsoft_outlook" and self.settings.OUTLOOK_ACCESS_TOKEN:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://graph.microsoft.com/v1.0/me/events",
                        headers={"Authorization": f"Bearer {self.settings.OUTLOOK_ACCESS_TOKEN}"},
                        json={
                            "subject": title,
                            "start": {"dateTime": start.isoformat(), "timeZone": "UTC"},
                            "end": {"dateTime": end.isoformat(), "timeZone": "UTC"},
                            "attendees": [{"emailAddress": {"address": attendee_email}, "type": "required"}],
                        },
                    )
                    resp.raise_for_status()
                    ev = resp.json()
                    return AdapterResult(
                        provider="microsoft_outlook",
                        mode="live",
                        success=True,
                        data={
                            "provider_event_id": ev.get("id"),
                            "meeting_link": ev.get("webLink"),
                            "provider_confirmed": True,
                            "status": "confirmed",
                        },
                    )
            except Exception as exc:
                return AdapterResult(
                    provider="microsoft_outlook",
                    mode="sandbox",
                    success=False,
                    error=str(exc),
                    data={"provider_confirmed": False, "status": "pending_confirmation"},
                )

        return AdapterResult(
            provider=provider or "sandbox",
            mode="sandbox",
            success=True,
            data={
                "provider_event_id": f"sandbox-cal-{uuid.uuid4().hex[:12]}",
                "meeting_link": None,
                "provider_confirmed": bool(simulate_provider_confirmation),
                "status": "confirmed" if simulate_provider_confirmation else "pending_confirmation",
                "note": (
                    "Confirmed via sandbox calendar callback."
                    if simulate_provider_confirmation
                    else "Awaiting calendar provider confirmation before marking confirmed."
                ),
            },
        )


class AhrefsAdapter:
    """Stage 3 SEO intelligence adapter (Domain Rating & backlink overview via Ahrefs API v3)."""

    def __init__(self):
        self.settings = get_settings()

    def get_domain_metrics(self, domain: str) -> AdapterResult:
        if self.settings.AHREFS_API_KEY:
            try:
                with httpx.Client(timeout=12.0) as client:
                    resp = client.get(
                        "https://api.ahrefs.com/v3/site-explorer/domain-rating",
                        headers={"Authorization": f"Bearer {self.settings.AHREFS_API_KEY}"},
                        params={"target": domain, "date": datetime.now(timezone.utc).strftime("%Y-%m-%d")},
                    )
                    resp.raise_for_status()
                    return AdapterResult(provider="ahrefs", mode="live", success=True, data=resp.json())
            except Exception as exc:
                return AdapterResult(provider="ahrefs", mode="sandbox", success=False, error=str(exc), data={})
        return AdapterResult(provider="ahrefs", mode="sandbox", success=True, data={"note": "Configure AHREFS_API_KEY to enable live SEO backlink metrics."})


class ShopifyAdapter:
    """Stage 3 / Stage 8 E-Commerce Store & Revenue adapter (Shopify Admin REST API)."""

    def __init__(self):
        self.settings = get_settings()

    def get_store_summary(self) -> AdapterResult:
        if self.settings.SHOPIFY_STORE_DOMAIN and self.settings.SHOPIFY_ACCESS_TOKEN:
            try:
                store = self.settings.SHOPIFY_STORE_DOMAIN.replace("https://", "").replace("http://", "").strip("/")
                with httpx.Client(timeout=12.0) as client:
                    resp = client.get(
                        f"https://{store}/admin/api/2025-01/orders/count.json",
                        headers={"X-Shopify-Access-Token": self.settings.SHOPIFY_ACCESS_TOKEN},
                        params={"status": "any"},
                    )
                    resp.raise_for_status()
                    return AdapterResult(provider="shopify", mode="live", success=True, data=resp.json())
            except Exception as exc:
                return AdapterResult(provider="shopify", mode="sandbox", success=False, error=str(exc), data={})
        return AdapterResult(provider="shopify", mode="sandbox", success=True, data={"note": "Configure SHOPIFY_STORE_DOMAIN and SHOPIFY_ACCESS_TOKEN for live store metrics."})


class WindsorAIAdapter:
    """Stage 8 Multi-Channel Ad Attribution & Marketing Analytics adapter (Windsor.ai)."""

    def __init__(self):
        self.settings = get_settings()

    def fetch_attribution(self, date_preset: str = "last_30d") -> AdapterResult:
        if self.settings.WINDSOR_API_KEY:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.get(
                        "https://connectors.windsor.ai/all",
                        params={
                            "api_key": self.settings.WINDSOR_API_KEY,
                            "date_preset": date_preset,
                            "fields": "source,campaign,clicks,spend,sessions",
                        },
                    )
                    resp.raise_for_status()
                    return AdapterResult(provider="windsor_ai", mode="live", success=True, data={"records": resp.json().get("data", [])[:50]})
            except Exception as exc:
                return AdapterResult(provider="windsor_ai", mode="sandbox", success=False, error=str(exc), data={"records": []})
        return AdapterResult(provider="windsor_ai", mode="sandbox", success=True, data={"records": [], "note": "Configure WINDSOR_API_KEY for live multi-channel ad attribution."})


class MondayCRMAdapter:
    """Stage 7 CRM & Sales Handoff Board sync adapter (monday.com GraphQL API)."""

    def __init__(self):
        self.settings = get_settings()

    def create_handoff_item(self, item_name: str, board_id: Optional[str] = None) -> AdapterResult:
        bid = board_id or self.settings.MONDAY_BOARD_ID
        if self.settings.MONDAY_API_KEY and bid:
            try:
                query = 'mutation ($board_id: ID!, $name: String!) { create_item(board_id: $board_id, item_name: $name) { id name } }'
                with httpx.Client(timeout=12.0) as client:
                    resp = client.post(
                        "https://api.monday.com/v2",
                        headers={"Authorization": self.settings.MONDAY_API_KEY, "Content-Type": "application/json"},
                        json={"query": query, "variables": {"board_id": str(bid), "name": item_name}},
                    )
                    resp.raise_for_status()
                    return AdapterResult(provider="monday_com", mode="live", success=True, data=resp.json().get("data", {}))
            except Exception as exc:
                return AdapterResult(provider="monday_com", mode="sandbox", success=False, error=str(exc), data={})
        return AdapterResult(provider="monday_com", mode="sandbox", success=True, data={"note": "Configure MONDAY_API_KEY and MONDAY_BOARD_ID for live board handoff sync."})

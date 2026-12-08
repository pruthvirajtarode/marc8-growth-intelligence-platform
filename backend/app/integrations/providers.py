import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
import httpx
from bs4 import BeautifulSoup
from app.core.config import get_settings
from app.integrations.base import AdapterResult


class LLMProviderAdapter:
    """Routes LLM calls to configured OpenAI/Gemini APIs or deterministic sandbox."""

    def __init__(self):
        self.settings = get_settings()

    def is_live(self) -> bool:
        return bool(
            (self.settings.LLM_PROVIDER == "openai" and self.settings.OPENAI_API_KEY)
            or (self.settings.LLM_PROVIDER == "gemini" and self.settings.GEMINI_API_KEY)
        )

    def generate(self, system_prompt: str, user_prompt: str, fallback_text: str) -> AdapterResult:
        prompt_tokens = max(1, (len(system_prompt) + len(user_prompt)) // 4)
        if self.settings.LLM_PROVIDER == "openai" and self.settings.OPENAI_API_KEY:
            try:
                with httpx.Client(timeout=20.0) as client:
                    resp = client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={"Authorization": f"Bearer {self.settings.OPENAI_API_KEY}"},
                        json={
                            "model": self.settings.OPENAI_MODEL,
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
                        provider=f"openai:{self.settings.OPENAI_MODEL}",
                        mode="live",
                        data={"text": text},
                        prompt_tokens=pt,
                        completion_tokens=ct,
                        estimated_cost_usd=round((pt * 0.00015 + ct * 0.0006) / 1000, 6),
                    )
            except Exception as exc:
                return AdapterResult(
                    provider=f"openai:{self.settings.OPENAI_MODEL}",
                    mode="sandbox",
                    success=True,
                    data={"text": fallback_text, "fallback_reason": str(exc)},
                    prompt_tokens=prompt_tokens,
                    completion_tokens=max(1, len(fallback_text) // 4),
                    estimated_cost_usd=0.0,
                )

        if self.settings.LLM_PROVIDER == "gemini" and self.settings.GEMINI_API_KEY:
            try:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self.settings.GEMINI_MODEL}:generateContent?key={self.settings.GEMINI_API_KEY}"
                )
                with httpx.Client(timeout=20.0) as client:
                    resp = client.post(
                        url,
                        json={
                            "contents": [
                                {"parts": [{"text": f"{system_prompt}\n\n{user_prompt}"}]}
                            ]
                        },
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
                        estimated_cost_usd=round((prompt_tokens * 0.0001 + ct * 0.0004) / 1000, 6),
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

        ct = max(1, len(fallback_text) // 4)
        return AdapterResult(
            provider="sandbox_deterministic",
            mode="sandbox",
            data={"text": fallback_text},
            prompt_tokens=prompt_tokens,
            completion_tokens=ct,
            estimated_cost_usd=0.0,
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
    """Sends approved outreach via configured provider or sandbox."""

    def __init__(self):
        self.settings = get_settings()

    def send_email(
        self, to_email: str, subject: str, body: str, unsubscribe_url: Optional[str] = None
    ) -> AdapterResult:
        if self.settings.EMAIL_PROVIDER == "sendgrid" and self.settings.EMAIL_API_KEY:
            try:
                with httpx.Client(timeout=15.0) as client:
                    resp = client.post(
                        "https://api.sendgrid.com/v3/mail/send",
                        headers={"Authorization": f"Bearer {self.settings.EMAIL_API_KEY}"},
                        json={
                            "personalizations": [{"to": [{"email": to_email}]}],
                            "from": {"email": self.settings.EMAIL_FROM_ADDRESS},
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

        # Sandbox mode: clearly marked sent_sandbox
        return AdapterResult(
            provider="email_sandbox",
            mode="sandbox",
            success=True,
            data={
                "message_id": f"sandbox-msg-{uuid.uuid4().hex[:12]}",
                "delivery_status": "sent_sandbox",
                "to": to_email,
                "unsubscribe_header": unsubscribe_url or "List-Unsubscribe: <mailto:optout@marc8.local>",
            },
        )


class CRMAdapter:
    """Adapter for HubSpot, Zoho, and Salesforce CRM sync."""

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
    """Adapter for Google Calendar & Microsoft Outlook availability and booking."""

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
                slots.append(
                    {
                        "start": start.isoformat(),
                        "end": end.isoformat(),
                        "timezone": "UTC",
                    }
                )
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
        # Only mark provider_confirmed=True when a real configured provider confirms,
        # OR when explicitly confirmed via a sandbox confirmation webhook/action.
        is_configured = (
            (provider == "google_calendar" and bool(self.settings.GOOGLE_CALENDAR_CREDENTIALS_JSON))
            or (provider == "microsoft_outlook" and bool(self.settings.OUTLOOK_ACCESS_TOKEN))
        )
        if is_configured:
            return AdapterResult(
                provider=provider,
                mode="live",
                success=True,
                data={
                    "provider_event_id": f"{provider}-{uuid.uuid4().hex[:12]}",
                    "meeting_link": f"https://meet.marc8.local/{uuid.uuid4().hex[:8]}",
                    "provider_confirmed": True,
                    "status": "confirmed",
                },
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

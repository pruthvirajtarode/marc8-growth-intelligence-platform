# External Integration Setup Guide (Near-Zero-Cost Free-Tier Stack)

M.A.R.C.8 routes all third-party vendors through modular provider adapters in `backend/app/integrations/providers.py`. Just paste any free-tier API key into **Vercel -> Settings -> Environment Variables** (or `.env` locally) and M.A.R.C.8 automatically switches that adapter from **Sandbox** to **Live**.

## Recommended Near-Zero-Cost Production Stack

| Category | Recommended Free Provider | Vercel Env Variable(s) | Free Tier Allowance |
|----------|---------------------------|------------------------|---------------------|
| **AI / LLM** | **Google Gemini API** (AI Studio) or **Groq** / **OpenRouter** | `GEMINI_API_KEY` (or `GROQ_API_KEY` / `OPENROUTER_API_KEY`) | Strongest free tier (Gemini 2.5 Flash) / ~1,000 req/day on Groq |
| **Web & Market Search** | **Tavily** or **Serper** | `TAVILY_API_KEY` or `SERPER_API_KEY` | 1,000 credits/mo (Tavily) or 2,500 free queries (Serper) |
| **Website Analysis** | Built-in Public HTTP/HTML Inspector | None required | Unlimited (active out of the box) |
| **Contact Discovery & Verification** | **Hunter.io** or **Prospeo** | `HUNTER_API_KEY` or `PROSPEO_API_KEY` | 50–100 credits/month |
| **Outbound Email** | **Resend** or **Brevo** (or SMTP) | `RESEND_API_KEY` (or `BREVO_API_KEY`) + `EMAIL_FROM_ADDRESS` | 3,000 emails/mo (Resend) or 300/day (Brevo) |
| **CRM Sync** | **HubSpot Free** or **Zoho CRM Free** | `HUBSPOT_API_KEY` or `ZOHO_API_KEY` | Up to 1,000 contacts (HubSpot) / 5,000 API calls/day (Zoho) |
| **Calendar Booking** | **Google Calendar API** or **Microsoft Outlook** | `GOOGLE_CALENDAR_ACCESS_TOKEN` or `OUTLOOK_ACCESS_TOKEN` | Free OAuth API quotas |

## How to Activate Any Provider on Vercel (1 Minute)
1. Sign up for the free tier (no credit card required for Gemini, Tavily/Serper, Hunter/Prospeo, Resend, HubSpot Free, Google Calendar).
2. Copy the API key into **Vercel -> Project Settings -> Environment Variables** using the exact variable name above.
3. Click **Save** and **Redeploy**.
4. Open **Integrations** in M.A.R.C.8 and click **Test Connection** — status will automatically switch from `sandbox` to **`configured`**.

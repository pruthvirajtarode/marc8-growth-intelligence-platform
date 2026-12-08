# External Integration Setup Guide

M.A.R.C.8 separates all third-party vendors behind modular provider adapters in `backend/app/integrations/providers.py`. When credentials are not configured in `.env`, adapters run in **Sandbox** mode and honestly report their status.

| Category | Supported Providers | Environment Variables | Default Behavior Without Keys |
|----------|---------------------|-----------------------|-------------------------------|
| **LLM** | OpenAI, Google Gemini | `LLM_PROVIDER`, `OPENAI_API_KEY`, `GEMINI_API_KEY` | `sandbox_deterministic` structured fallback |
| **Web Search** | Tavily, Serper, Brave | `SEARCH_PROVIDER`, `SEARCH_API_KEY` | Sandbox market taxonomy assessment |
| **Website Analysis** | Built-in HTTP/HTML Inspector | None required | Live public HTTP fetch with 6s timeout; safe fallback if unreachable |
| **Business / Contact Data** | Apollo, Clearbit, Hunter | `DATA_PROVIDER`, `DATA_PROVIDER_API_KEY` | Sandbox candidate discovery (always tagged `unverified`) |
| **Email Delivery** | SendGrid, Postmark, SMTP | `EMAIL_PROVIDER`, `EMAIL_API_KEY`, `EMAIL_FROM_ADDRESS` | `sent_sandbox` (requires prior human approval) |
| **CRM** | HubSpot, Zoho, Salesforce | `CRM_PROVIDER`, `HUBSPOT_API_KEY`, `ZOHO_API_KEY`, `SALESFORCE_ACCESS_TOKEN` | `synced_sandbox` |
| **Calendar** | Google Calendar, Microsoft Outlook | `CALENDAR_PROVIDER`, `GOOGLE_CALENDAR_CREDENTIALS_JSON`, `OUTLOOK_ACCESS_TOKEN` | `pending_confirmation` until confirmed |

After adding approved credentials to `.env`, restart the backend and click **Test Connection** in the **Integrations** screen to verify status transitions from `sandbox` to `configured`.

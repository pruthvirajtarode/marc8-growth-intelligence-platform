# M.A.R.C.8 — AI-Powered B2B Growth Intelligence Platform

**Market Analysis, Research & Conversion — 8-Step Growth Engine**

M.A.R.C.8 transforms market intelligence into qualified B2B sales meetings through an evidence-led, human-supervised, eight-stage multi-agent workflow.

## Core Eight-Stage Workflow

1. **Market Mapping & Intelligence** (`MarketResearchAgent`) — Ranked Market Opportunity Reports with rationale, sources, and confidence indicators.
2. **Audience & ICP Architecture** (`ICPAgent`) — Natural-language & structured ICP profiles, buyer personas, positive/negative criteria, and exclusion rules.
3. **Research, Recognition & Opportunity Detection** (`WebsiteAnalystAgent`, `SEOAnalystAgent`, `CompetitorAnalystAgent`, `GrowthSignalAgent`, `OpportunityAnalystAgent`) — Public website & SEO inspection with evidence URLs, timestamps, and recommended services.
4. **Contact Identification & Qualification** (`LeadDiscoveryAgent`) — Decision-maker discovery, deduplication, ICP matching, transparent scoring, and honest verification status.
5. **Offer Intelligence & Personalized Outreach** (`OfferOutreachAgent`, `CopywritingAgent`) — Personalized email drafts, mini-audits, follow-up sequences, and **mandatory human approval gates**.
6. **Engagement, Follow-up & Conversation Intelligence** (`ConversationIntelligenceAgent`) — Chronological inbox, intent & objection classification, automatic opt-out suppression, and next-action guidance.
7. **Booking, Handoff & Sales Enablement** (`BookingHandoffAgent`) — Calendar availability, provider-confirmed meeting gate, Sales Handoff Dossiers, and CRM sync adapters (HubSpot, Zoho, Salesforce).
8. **Optimization, Analytics & Revenue Learning** (`RevenueOptimizationAgent`) — Real funnel metrics strictly separating estimated pipeline value from verified actual closed revenue, plus Weekly Growth Intelligence Reports.

## Tech Stack (Proposed Architecture per PRD §5.1)

- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **Orchestration & Workers:** Central `WorkflowOrchestrator` state machine + Celery & Redis
- **Database:** PostgreSQL 16 (`pgvector/pgvector:pg16` in Docker) with zero-setup SQLite fallback for local development

## Quick Start

See [docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) for local startup, [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for Docker & production deployment, and [docs/TESTING.md](docs/TESTING.md) for running automated tests.

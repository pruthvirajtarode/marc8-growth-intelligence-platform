# M.A.R.C.8 Technical Decisions & Open Approvals

This document records implementation choices made during development and explicitly preserves the distinction between **Confirmed PRD Requirements** and **Proposed / Unapproved Decisions** from `MARC8_PRD_and_Technical_Architecture.pdf` (Sections 2, 5, 6, 8, 10, Appendix A).

---

## 1. Proposed Architecture Choices Adopted for Implementation

| Decision Area | Implemented Choice | PRD Status | Rationale |
|---------------|--------------------|------------|-----------|
| Frontend Stack | React 19 + TypeScript + Vite + Tailwind CSS | **Proposed** in PRD §5.1 | Matches PRD candidate technology; enables fast, type-safe enterprise SaaS UI. |
| Backend Stack | Python 3.12 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic | **Proposed** in PRD §5.1 | Matches PRD candidate technology; automatic OpenAPI docs and strict schema validation. |
| Database | PostgreSQL 16 (+ pgvector image in Docker Compose); SQLite fallback for zero-setup local dev/test | **Proposed** in PRD §5.1 | Portable SQLAlchemy models ensure parity between local testing and PostgreSQL production. |
| Orchestration | Central `WorkflowOrchestrator` state-machine engine (LangGraph-compatible node/state graph pattern) | **Proposed** in PRD §5.1 & §6.1 | Enforces stage dependencies, persistent state, retries, pause/resume, idempotency, and human approval gates without unpredictable agent-to-agent calls. |
| Stage 3 & Stage 5 Agent Grouping | Modular specialist agent classes invoked by the stage orchestrator (5 specialists in Stage 3, 2 in Stage 5) | **Open decision** in PRD §6.4 | Keeps each specialist independently testable while preserving a unified stage output contract. |
| Async / Background Jobs | Celery + Redis task layer configured in `backend/app/workers/` with synchronous fallback when Redis is unavailable locally | **Proposed** in PRD §5.1 | Supports worker scaling in Docker/production while keeping local development simple and reliable. |
| Password Hashing & Auth | Direct `bcrypt` hashing + HS256 JWT access tokens + backend RBAC across 6 roles | **Proposed** in PRD §2.1 & §8.2 | Implements all 6 roles required by project specification with backend-enforced permissions. |
| Multi-Tenancy | `workspace_id` scoped on all domain entities (default workspace created on bootstrap) | **Open decision** in PRD §10.2 | Supports single-organization internal use immediately while remaining ready for multi-tenant SaaS expansion. |

---

## 2. External Integrations & Sandbox Policy

No external paid API keys or vendor contracts have been confirmed yet (PRD §8.1, §9.2, §10.2). Therefore:
- Every integration category (Web Search, Website Analysis, Business/Contact Data, LLM, Email, CRM [HubSpot, Zoho, Salesforce], Calendar [Google Calendar, Microsoft Outlook]) is implemented behind a clean **Provider Adapter Interface**.
- When valid environment credentials are provided, adapters execute against the configured provider APIs.
- When credentials are absent, adapters operate in an explicit **`sandbox`** or **`not_configured`** mode, clearly surfaced in the UI and API responses.
- **Non-negotiable integrity rules:**
  - Never fabricate credentials or claim an unconfigured integration is live.
  - Never claim unverified contact details are verified.
  - Never mark a meeting `confirmed` without calendar provider confirmation.
  - Never send external outreach without an authorized human approval record.
  - Never fabricate closed revenue or dashboard metrics; all metrics derive strictly from database records.

---

## 3. Open Project Owner Decisions (From PRD §10.2)

The following items remain pending formal sign-off from the project owner before production launch:
1. Internal sales tool vs. multi-tenant commercial SaaS deployment model.
2. Initial target services, industries, and geographies for production campaigns.
3. Final confirmation of user roles and outreach approval authorities.
4. Approved LLM provider, model selection, data retention policy, and token budget.
5. Approved web search, website intelligence, contact discovery, and email verification vendors.
6. Target production CRM (HubSpot, Zoho, or Salesforce) and source-of-truth sync rules.
7. Email sending domain, SPF/DKIM/DMARC authentication, and calendar provider (Google vs. Outlook).
8. Cloud hosting provider, production budget, backup RPO/RTO, and compliance sign-off.

# M.A.R.C.8 API Documentation

Interactive Swagger/OpenAPI documentation is served automatically at `GET /docs` and `GET /redoc`.

All protected endpoints require `Authorization: Bearer <jwt_token>` and enforce backend RBAC permissions.

## Endpoint Groups

| Domain | Base Path | Key Endpoints |
|--------|-----------|---------------|
| System | `/health` | `GET /health` |
| Auth | `/api/auth` | `POST /login`, `POST /register`, `GET /me` |
| Users & RBAC | `/api/users` | `GET /`, `POST /`, `PATCH /{id}`, `GET /roles`, `GET /audit-logs` |
| Campaigns | `/api/campaigns` | `GET /`, `POST /`, `GET /{id}`, `PATCH /{id}`, `POST /{id}/pause`, `POST /{id}/resume` |
| Stage 1: Markets | `/api/markets` | `GET /`, `POST /research` |
| Stage 2: ICP | `/api/icp` | `GET /`, `POST /generate` |
| Stage 3: Companies & Research | `/api/companies`, `/api/research` | `GET/POST /api/companies`, `GET /api/research/audits`, `POST /api/research/analyze` |
| Stage 4: Contacts & Leads | `/api/contacts`, `/api/leads` | `GET/POST /api/contacts`, `GET /api/leads`, `POST /api/leads/discover` |
| Stage 5: Outreach | `/api/outreach` | `GET /`, `POST /generate`, `PATCH /{id}`, `POST /{id}/approval`, `POST /{id}/send` |
| Stage 6: Conversations | `/api/conversations` | `GET /`, `POST /ingest-reply`, `POST /{id}/reply` |
| Stage 7: Meetings & Handoffs | `/api/meetings`, `/api/handoffs` | `GET /availability`, `GET/POST /meetings`, `POST /meetings/{id}/confirm`, `GET/POST /handoffs/generate`, `POST /handoffs/{id}/sync-crm` |
| Stage 8: Analytics & Revenue | `/api/analytics` | `GET /dashboard`, `GET/POST /revenue`, `GET /reports`, `POST /weekly-report` |
| AI Agent Monitoring | `/api/agents` | `GET /runs`, `GET /runs/{id}` |
| Integrations | `/api/integrations` | `GET /`, `PATCH /{id}`, `POST /{id}/test` |
| Settings | `/api/settings` | `GET/PATCH /`, `POST/DELETE /suppressions` |

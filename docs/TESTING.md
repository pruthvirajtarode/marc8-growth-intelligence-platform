# Testing Guide

## Backend Automated Test Suite (Pytest)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```
Covers:
- `tests/test_auth_rbac.py`: Health check, JWT login/register, invalid credentials, 6-role RBAC enforcement.
- `tests/test_pipeline_e2e.py`: Full 17-step end-to-end 8-stage workflow (campaign -> market -> NL ICP -> company dedup & 5-agent research -> contacts & lead scoring -> outreach generation, unapproved send block, approval & sandbox send -> inbound reply classification -> calendar confirmation gate -> handoff dossier & CRM sync -> pipeline vs actual closed revenue separation -> weekly report -> dashboard KPIs -> agent traces).
- `tests/test_orchestrator_edge_cases.py`: Idempotency deduplication, campaign pause/resume blocking, automatic opt-out suppression enforcement.

## Frontend Automated Test Suite & Production Build (Vitest + TypeScript + Vite)
```powershell
cd frontend
npm test
npm run build
```
Covers:
- Official M.A.R.C.8 logo rendering, login/register form interactions, status badge rendering, full TypeScript strict compilation, and production bundle verification.

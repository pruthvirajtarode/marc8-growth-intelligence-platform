# Deployment & Operations Guide

## 1. Docker Compose Stack (PostgreSQL + pgvector, Redis, Backend, Celery Worker, Frontend)
```bash
cp .env.example .env
# Edit .env with strong SECRET_KEY, POSTGRES_PASSWORD, and approved provider credentials
docker compose up -d --build
```
Services exposed:
- Frontend (Nginx + SPA + API reverse proxy): `http://localhost:3000`
- Backend FastAPI API: `http://localhost:8000`
- PostgreSQL 16 (pgvector): `localhost:5432`
- Redis 7: `localhost:6379`

## 2. Database Migrations (Alembic)
```bash
cd backend
alembic upgrade head
```

## 3. Production Security Checklist
- Set a unique 64+ character `SECRET_KEY` via your cloud secrets manager.
- Terminate TLS/HTTPS at the load balancer or reverse proxy (Nginx / Cloudflare / AWS ALB).
- Restrict `CORS_ORIGINS` to your production web domain.
- Change `BOOTSTRAP_ADMIN_PASSWORD` and disable public self-registration if deploying as an internal tool.
- Never commit `.env` files or API keys to Git.

## 4. Database Backups & Recovery
```bash
# Backup PostgreSQL database
docker compose exec postgres pg_dump -U marc8 marc8 > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore PostgreSQL database
cat backup_file.sql | docker compose exec -T postgres psql -U marc8 -d marc8
```

## 5. Health & Monitoring
- `GET /health` verifies API responsiveness and live database connectivity.
- Structured JSON logs are emitted to `stdout` for ingestion by Datadog, CloudWatch, or Loki.
- Agent execution metrics, token usage, latency, and errors are persisted in `agent_runs` and `execution_logs` and viewable in the UI under **AI Agent Monitoring**.

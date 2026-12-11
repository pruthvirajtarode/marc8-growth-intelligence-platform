from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.api.routes import (
    agents,
    analytics,
    auth,
    campaigns,
    companies,
    contacts,
    conversations,
    handoffs,
    icp,
    integrations,
    leads,
    markets,
    meetings,
    outreach,
    research,
    services as services_route,
    settings as settings_route,
    users,
)
from app.core.config import get_settings
from app.core.database import SessionLocal, engine
from app.core.logging_config import setup_logging
from app.core.rate_limit import RateLimitMiddleware
from app.models.base import Base
from app.services.bootstrap import bootstrap_system

settings = get_settings()
setup_logging("DEBUG" if settings.DEBUG else "INFO")


_initialized = False


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _initialized
    if not _initialized:
        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            bootstrap_system(db)
        finally:
            db.close()
        _initialized = True
    yield


app = FastAPI(
    title="M.A.R.C.8 — B2B Growth Intelligence Platform API",
    description="Market Analysis, Research & Conversion — 8-Step Growth Engine API.",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(RateLimitMiddleware, requests_per_minute=settings.RATE_LIMIT_REQUESTS_PER_MINUTE)

# Mount all domain routers
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(campaigns.router)
app.include_router(markets.router)
app.include_router(icp.router)
app.include_router(companies.router)
app.include_router(research.router)
app.include_router(contacts.router)
app.include_router(leads.router)
app.include_router(outreach.router)
app.include_router(conversations.router)
app.include_router(meetings.router)
app.include_router(handoffs.router)
app.include_router(agents.router)
app.include_router(analytics.router)
app.include_router(integrations.router)
app.include_router(services_route.router)
app.include_router(settings_route.router)


@app.get("/health", tags=["System"])
def health_check():
    db_ok = True
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "database": "connected" if db_ok else "unreachable",
    }

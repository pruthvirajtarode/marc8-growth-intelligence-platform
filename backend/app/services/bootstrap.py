import uuid
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.rbac import ROLE_DISPLAY_NAMES, ROLE_PERMISSIONS, RoleName
from app.core.security import hash_password
from app.models.entities import IntegrationConfig, Role, User, Workspace

BOOTSTRAP_NAMESPACE = uuid.UUID("7f3c8e2a-4b1d-4e9a-9c5f-8a2b6d1e3f4a")


def _stable_id(kind: str, key: str) -> str:
    return str(uuid.uuid5(BOOTSTRAP_NAMESPACE, f"{kind}:{key.lower()}"))

DEFAULT_INTEGRATIONS = [
    ("search", "web_search", "Approved Web Search API (Tavily / Serper / Brave)"),
    ("website", "website_analyzer", "Public Website & SEO Analyzer (HTTP + HTML parser)"),
    ("business_data", "contact_discovery", "Business & Contact Data Provider (Hunter.io / Prospeo / Apollo.io)"),
    ("business_data", "apollo", "Apollo.io B2B Buyer Discovery & Contact Enrichment Adapter"),
    ("llm", "llm_gateway", "LLM Provider Gateway (Gemini / Groq / OpenRouter / OpenAI)"),
    ("email", "email_delivery", "Transactional & Outreach Email Provider (Resend / Brevo / SMTP)"),
    ("seo", "ahrefs", "Ahrefs SEO Domain Rating, Backlinks & Organic Intelligence Adapter"),
    ("ecommerce", "shopify", "Shopify Store Analytics, E-Commerce Audit & Order Revenue Adapter"),
    ("analytics", "windsor_ai", "Windsor.ai Multi-Channel Ad Attribution & Marketing Analytics Adapter"),
    ("crm", "hubspot", "HubSpot CRM Adapter"),
    ("crm", "monday_com", "monday.com CRM & Sales Handoff Board Adapter"),
    ("crm", "zoho", "Zoho CRM Adapter"),
    ("crm", "salesforce", "Salesforce CRM Adapter (Pending Approval)"),
    ("calendar", "google_calendar", "Google Calendar Adapter"),
    ("calendar", "microsoft_outlook", "Microsoft Outlook Calendar Adapter"),
]


def bootstrap_system(db: Session) -> None:
    """Idempotently seed roles, default workspace, bootstrap admin, and integration registry."""
    settings = get_settings()

    # Fast-path: if bootstrap admin & integrations are already seeded, skip 20+ redundant queries
    admin_email = settings.BOOTSTRAP_ADMIN_EMAIL.lower()
    if db.query(User.id).filter(User.email == admin_email).first() is not None:
        return

    # 1. Seed all 6 RBAC roles with deterministic IDs (consistent across serverless instances)
    role_map = {}
    for role_enum in RoleName:
        role = db.query(Role).filter(Role.name == role_enum.value).first()
        if not role:
            role = Role(
                id=_stable_id("role", role_enum.value),
                name=role_enum.value,
                display_name=ROLE_DISPLAY_NAMES[role_enum.value],
                description=f"Standard {ROLE_DISPLAY_NAMES[role_enum.value]} role for M.A.R.C.8",
                permissions=sorted(list(ROLE_PERMISSIONS[role_enum.value])),
            )
            db.add(role)
            db.flush()
        role_map[role_enum.value] = role

    # 2. Seed default workspace with deterministic ID
    workspace = db.query(Workspace).filter(Workspace.slug == "default").first()
    if not workspace:
        workspace = Workspace(
            id=_stable_id("workspace", "default"),
            name=settings.BOOTSTRAP_WORKSPACE_NAME,
            slug="default",
            require_outreach_approval=True,
            data_retention_days=365,
            daily_outreach_limit=50,
            settings_json={"platform": "M.A.R.C.8", "outreach_approval_enforced": True},
        )
        db.add(workspace)
        db.flush()

    # 3. Seed bootstrap Super Admin with deterministic ID
    admin_email = settings.BOOTSTRAP_ADMIN_EMAIL.lower()
    admin = db.query(User).filter(User.email == admin_email).first()
    if not admin:
        admin = User(
            id=_stable_id("user", admin_email),
            workspace_id=workspace.id,
            role_id=role_map[RoleName.SUPER_ADMIN.value].id,
            email=admin_email,
            full_name="M.A.R.C.8 Super Admin",
            hashed_password=hash_password(settings.BOOTSTRAP_ADMIN_PASSWORD),
            is_active=True,
        )
        db.add(admin)
        db.flush()

    # 4. Seed integration adapter registry with honest status based on env vars
    for category, provider_name, description in DEFAULT_INTEGRATIONS:
        existing = (
            db.query(IntegrationConfig)
            .filter(
                IntegrationConfig.workspace_id == workspace.id,
                IntegrationConfig.category == category,
                IntegrationConfig.provider_name == provider_name,
            )
            .first()
        )
        if not existing:
            status = _detect_initial_status(category, provider_name, settings)
            db.add(
                IntegrationConfig(
                    workspace_id=workspace.id,
                    category=category,
                    provider_name=provider_name,
                    status=status,
                    is_enabled=True,
                    config_metadata={"description": description, "mode": status},
                )
            )

    db.commit()


def _detect_initial_status(category: str, provider_name: str, settings) -> str:
    if category == "website":
        return "configured"  # Built-in safe HTTP analyzer works out of the box
    if category == "llm" and (
        settings.GEMINI_API_KEY
        or settings.GROQ_API_KEY
        or settings.OPENROUTER_API_KEY
        or settings.OPENAI_API_KEY
    ):
        return "configured"
    if category == "search" and (
        settings.TAVILY_API_KEY or settings.SERPER_API_KEY or settings.SEARCH_API_KEY
    ):
        return "configured"
    if provider_name == "apollo":
        return "configured" if settings.APOLLO_API_KEY else "sandbox"
    if category == "business_data" and (
        settings.HUNTER_API_KEY or settings.PROSPEO_API_KEY or settings.APOLLO_API_KEY or settings.DATA_PROVIDER_API_KEY
    ):
        return "configured"
    if category == "email" and (
        settings.RESEND_API_KEY
        or settings.BREVO_API_KEY
        or settings.EMAIL_API_KEY
        or settings.SMTP_HOST
    ):
        return "configured"
    if provider_name == "ahrefs" and settings.AHREFS_API_KEY:
        return "configured"
    if provider_name == "shopify" and (settings.SHOPIFY_STORE_DOMAIN and settings.SHOPIFY_ACCESS_TOKEN):
        return "configured"
    if provider_name == "windsor_ai" and settings.WINDSOR_API_KEY:
        return "configured"
    if provider_name == "monday_com" and settings.MONDAY_API_KEY:
        return "configured"
    if provider_name == "hubspot" and settings.HUBSPOT_API_KEY:
        return "configured"
    if provider_name == "zoho" and settings.ZOHO_API_KEY:
        return "configured"
    if provider_name == "salesforce" and settings.SALESFORCE_ACCESS_TOKEN:
        return "configured"
    if provider_name == "google_calendar" and (
        settings.GOOGLE_CALENDAR_ACCESS_TOKEN or settings.GOOGLE_CALENDAR_CREDENTIALS_JSON
    ):
        return "configured"
    if provider_name == "microsoft_outlook" and settings.OUTLOOK_ACCESS_TOKEN:
        return "configured"
    return "sandbox"

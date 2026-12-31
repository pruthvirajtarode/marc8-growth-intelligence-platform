from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "M.A.R.C.8"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False

    SECRET_KEY: str = "dev-insecure-change-me-in-production-64-bytes-minimum-key-string"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480

    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,https://marc8-growth-intelligence-platform.vercel.app,https://marc8.canvasa.in"

    DATABASE_URL: str = "sqlite:///./marc8.db"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120

    BOOTSTRAP_ADMIN_EMAIL: str = "admin@marc8.io"
    BOOTSTRAP_ADMIN_PASSWORD: str = "ChangeMe123!"
    BOOTSTRAP_WORKSPACE_NAME: str = "M.A.R.C.8 Default Workspace"

    # External provider configs (blank = sandbox/unconfigured)
    LLM_PROVIDER: str = "sandbox"  # gemini | groq | openrouter | openai | sandbox
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "meta-llama/llama-3.3-70b-instruct:free"

    SEARCH_PROVIDER: str = "sandbox"  # tavily | serper | brave | custom | sandbox
    SEARCH_API_KEY: str = ""
    TAVILY_API_KEY: str = ""
    SERPER_API_KEY: str = ""
    SEARCH_BASE_URL: str = ""

    DATA_PROVIDER: str = "sandbox"  # hunter | prospeo | apollo | sandbox
    DATA_PROVIDER_API_KEY: str = ""
    HUNTER_API_KEY: str = ""
    PROSPEO_API_KEY: str = ""
    APOLLO_API_KEY: str = ""

    EMAIL_PROVIDER: str = "sandbox"  # resend | brevo | sendgrid | smtp | sandbox
    EMAIL_API_KEY: str = ""
    RESEND_API_KEY: str = ""
    BREVO_API_KEY: str = ""
    EMAIL_FROM_ADDRESS: str = "onboarding@resend.dev"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""

    CRM_PROVIDER: str = "sandbox"  # hubspot | zoho | salesforce | sandbox
    HUBSPOT_API_KEY: str = ""
    ZOHO_API_KEY: str = ""
    ZOHO_API_DOMAIN: str = "https://www.zohoapis.com"
    SALESFORCE_ACCESS_TOKEN: str = ""
    SALESFORCE_INSTANCE_URL: str = ""

    CALENDAR_PROVIDER: str = "sandbox"  # google_calendar | microsoft_outlook | sandbox
    GOOGLE_CALENDAR_CREDENTIALS_JSON: str = ""
    GOOGLE_CALENDAR_ACCESS_TOKEN: str = ""
    OUTLOOK_ACCESS_TOKEN: str = ""

    # Growth, SEO, E-Commerce & Ops Connectors
    AHREFS_API_KEY: str = ""
    SHOPIFY_STORE_DOMAIN: str = ""
    SHOPIFY_ACCESS_TOKEN: str = ""
    WINDSOR_API_KEY: str = ""
    MONDAY_API_KEY: str = ""
    MONDAY_BOARD_ID: str = ""

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

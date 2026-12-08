from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, IDMixin, TimestampMixin, utcnow


class Workspace(Base, IDMixin, TimestampMixin):
    __tablename__ = "workspaces"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    require_outreach_approval: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    data_retention_days: Mapped[int] = mapped_column(Integer, default=365, nullable=False)
    daily_outreach_limit: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    settings_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class Role(Base, IDMixin, TimestampMixin):
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    permissions: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)


class User(Base, IDMixin, TimestampMixin):
    __tablename__ = "users"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("roles.id"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    role: Mapped["Role"] = relationship("Role", lazy="joined")
    workspace: Mapped["Workspace"] = relationship("Workspace", lazy="joined")


class Campaign(Base, IDMixin, TimestampMixin):
    __tablename__ = "campaigns"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    goal: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_service: Mapped[str] = mapped_column(String(255), default="B2B Growth & Digital Strategy", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="draft", nullable=False, index=True
    )  # draft | active | paused | completed | archived
    current_stage: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    workflow_state: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    selected_market_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    selected_icp_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)


class Market(Base, IDMixin, TimestampMixin):
    __tablename__ = "markets"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=True, index=True
    )
    industry: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    sub_industry: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    geography: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    market_description: Mapped[str] = mapped_column(Text, nullable=False)
    segments: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    competitor_landscape: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    opportunity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    rank: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    research_sources: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    confidence_indicator: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)
    research_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ICPProfile(Base, IDMixin, TimestampMixin):
    __tablename__ = "icp_profiles"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    natural_language_input: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    industries: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    geographies: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    company_size_min: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    company_size_max: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    revenue_range: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    decision_maker_roles: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    positive_criteria: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    negative_criteria: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    exclusion_rules: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    personas: Mapped[List["BuyerPersona"]] = relationship(
        "BuyerPersona", back_populates="icp_profile", cascade="all, delete-orphan", lazy="selectin"
    )


class BuyerPersona(Base, IDMixin, TimestampMixin):
    __tablename__ = "buyer_personas"

    icp_profile_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("icp_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    department: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    seniority: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    pain_points: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    goals: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    messaging_angle: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    icp_profile: Mapped["ICPProfile"] = relationship("ICPProfile", back_populates="personas")


class Company(Base, IDMixin, TimestampMixin):
    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint("workspace_id", "domain", name="uq_company_workspace_domain"),
    )

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    website_url: Mapped[str] = mapped_column(String(500), nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    geography: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    employee_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    technologies: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    source_provider: Mapped[str] = mapped_column(String(100), default="manual", nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(String(32), default="unverified", nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class ResearchRecord(Base, IDMixin, TimestampMixin):
    """Stores raw source evidence separated from AI interpretations (PRD §7.3)."""
    __tablename__ = "research_records"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), default="web_page", nullable=False)
    raw_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="observed", nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.7, nullable=False)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CompanyAudit(Base, IDMixin, TimestampMixin):
    """Structured Stage 3 Prospect Intelligence Report."""
    __tablename__ = "company_audits"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    website_findings: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    seo_findings: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    competitor_findings: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    growth_signals: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    challenges: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    opportunities: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_service: Mapped[str] = mapped_column(String(255), nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_links: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    confidence_indicator: Mapped[str] = mapped_column(String(32), default="medium", nullable=False)


class Contact(Base, IDMixin, TimestampMixin):
    __tablename__ = "contacts"
    __table_args__ = (
        UniqueConstraint("workspace_id", "email", name="uq_contact_workspace_email"),
    )

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    job_title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    source_provider: Mapped[str] = mapped_column(String(100), default="manual", nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="unverified", nullable=False
    )  # unverified | verified | risky | invalid
    is_suppressed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Lead(Base, IDMixin, TimestampMixin):
    __tablename__ = "leads"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(32), default="new", nullable=False, index=True
    )  # new | qualified | contacted | warm | meeting_booked | handoff | disqualified | suppressed
    score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)
    icp_match_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    qualification_rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source: Mapped[str] = mapped_column(String(100), default="lead_discovery_agent", nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="unverified", nullable=False)


class LeadScore(Base, IDMixin, TimestampMixin):
    __tablename__ = "lead_scores"

    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    icp_fit_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    signal_strength_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    contact_quality_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    scoring_model_version: Mapped[str] = mapped_column(String(50), default="v1.0", nullable=False)
    breakdown: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)


class OutreachAsset(Base, IDMixin, TimestampMixin):
    __tablename__ = "outreach_assets"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(String(32), default="email", nullable=False)
    matched_service: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    mini_audit_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    follow_up_sequence: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    approval_status: Mapped[str] = mapped_column(
        String(32), default="pending_approval", nullable=False, index=True
    )  # draft | pending_approval | approved | rejected
    delivery_status: Mapped[str] = mapped_column(
        String(32), default="not_sent", nullable=False, index=True
    )  # not_sent | queued | sent_sandbox | sent_live | failed | suppressed
    approved_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


class Conversation(Base, IDMixin, TimestampMixin):
    __tablename__ = "conversations"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    channel: Mapped[str] = mapped_column(String(32), default="email", nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="open", nullable=False, index=True
    )  # open | warm | objection | qualified | closed_negative | booked
    classification: Mapped[str] = mapped_column(
        String(64), default="awaiting_reply", nullable=False
    )  # awaiting_reply | positive_interest | objection | question | negative | out_of_office
    detected_objections: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_next_action: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    messages: Mapped[List["Message"]] = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.sent_at",
        lazy="selectin",
    )


class Message(Base, IDMixin, TimestampMixin):
    __tablename__ = "messages"

    conversation_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    outreach_asset_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("outreach_assets.id", ondelete="SET NULL"), nullable=True
    )
    direction: Mapped[str] = mapped_column(String(16), nullable=False)  # outbound | inbound
    sender: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    classification: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation: Mapped["Conversation"] = relationship("Conversation", back_populates="messages")


class Meeting(Base, IDMixin, TimestampMixin):
    __tablename__ = "meetings"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    contact_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("contacts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    scheduled_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    timezone_name: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    calendar_provider: Mapped[str] = mapped_column(String(64), default="sandbox", nullable=False)
    provider_event_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    meeting_link: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        String(32), default="pending_confirmation", nullable=False, index=True
    )  # pending_confirmation | confirmed | completed | cancelled | no_show
    provider_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class SalesHandoff(Base, IDMixin, TimestampMixin):
    __tablename__ = "sales_handoffs"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    meeting_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("meetings.id", ondelete="SET NULL"), nullable=True, index=True
    )
    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_sales_rep: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    executive_briefing: Mapped[str] = mapped_column(Text, nullable=False)
    prospect_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    conversation_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    recommended_talking_points: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    crm_provider: Mapped[str] = mapped_column(String(64), default="sandbox", nullable=False)
    crm_sync_status: Mapped[str] = mapped_column(
        String(32), default="not_synced", nullable=False
    )  # not_synced | synced_sandbox | synced_live | failed
    crm_record_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    handoff_status: Mapped[str] = mapped_column(
        String(32), default="ready", nullable=False
    )  # ready | handed_off | accepted | completed


class AgentRun(Base, IDMixin, TimestampMixin):
    __tablename__ = "agent_runs"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    triggered_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True, index=True)
    stage_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    agent_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(32), default="queued", nullable=False, index=True
    )  # queued | running | completed | failed | paused | awaiting_approval
    input_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    output_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    provider_mode: Mapped[str] = mapped_column(String(32), default="sandbox", nullable=False)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ExecutionLog(Base, IDMixin, TimestampMixin):
    __tablename__ = "execution_logs"

    agent_run_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[str] = mapped_column(String(16), default="INFO", nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    logged_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IntegrationConfig(Base, IDMixin, TimestampMixin):
    __tablename__ = "integrations"
    __table_args__ = (
        UniqueConstraint("workspace_id", "category", "provider_name", name="uq_integration_provider"),
    )

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )  # search | website | business_data | llm | email | crm | calendar
    provider_name: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default="not_configured", nullable=False
    )  # not_configured | sandbox | configured | error
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    config_metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_check_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ApprovalRecord(Base, IDMixin, TimestampMixin):
    __tablename__ = "approval_records"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)  # approved | rejected
    reviewer_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RevenueRecord(Base, IDMixin, TimestampMixin):
    """Strictly separates actual closed revenue from estimated pipeline value."""
    __tablename__ = "revenue_records"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="CASCADE"), nullable=False, index=True
    )
    company_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("companies.id", ondelete="SET NULL"), nullable=True
    )
    lead_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("leads.id", ondelete="SET NULL"), nullable=True
    )
    opportunity_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stage: Mapped[str] = mapped_column(
        String(32), default="opportunity", nullable=False, index=True
    )  # opportunity | proposal | negotiation | closed_won | closed_lost
    estimated_pipeline_value: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    actual_closed_revenue: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class AnalyticsSnapshot(Base, IDMixin, TimestampMixin):
    __tablename__ = "analytics_snapshots"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    campaign_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("campaigns.id", ondelete="SET NULL"), nullable=True, index=True
    )
    report_type: Mapped[str] = mapped_column(String(64), default="weekly_growth_report", nullable=False)
    period_label: Mapped[str] = mapped_column(String(64), nullable=False)
    metrics: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    recommendations: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)


class AuditLog(Base, IDMixin, TimestampMixin):
    __tablename__ = "audit_logs"

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)


class SuppressionEntry(Base, IDMixin, TimestampMixin):
    __tablename__ = "suppression_entries"
    __table_args__ = (
        UniqueConstraint("workspace_id", "email", name="uq_suppression_workspace_email"),
    )

    workspace_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False, index=True
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    reason: Mapped[str] = mapped_column(String(255), default="opt_out", nullable=False)
    added_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)

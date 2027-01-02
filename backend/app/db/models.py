from __future__ import annotations

from datetime import date, datetime
from typing import Any, List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utcnow


# ---------------------------------------------------------------------------
# Identity & Student Profile
# ---------------------------------------------------------------------------

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(512), nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="student", server_default="student", nullable=False, index=True)
    # student | admin
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false", nullable=False)
    email_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    profile: Mapped[Optional["StudentProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    career_preference: Mapped[Optional["CareerPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    notification_preference: Mapped[Optional["NotificationPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    skills: Mapped[List["StudentSkill"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    projects: Mapped[List["Project"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    certificates: Mapped[List["Certificate"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    roadmap_items: Mapped[List["RoadmapItem"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    saved_opportunities: Mapped[List["SavedOpportunity"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    applications: Mapped[List["Application"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    recommendations: Mapped[List["Recommendation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    conversations: Mapped[List["Conversation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    auth_tokens: Mapped[List["AuthToken"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    email_reminder_logs: Mapped[List["EmailReminderLog"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class StudentProfile(Base, TimestampMixin):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    college: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    university: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    degree: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    department: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    current_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1..6
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cgpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cgpa_scale: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    programming_languages: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    interests: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    career_goals: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    achievements: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_locations: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    internship_preferences: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    github_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    linkedin_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    portfolio_url: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    academic_progress_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    courses_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hackathons_participated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")


class CareerPreference(Base, TimestampMixin):
    __tablename__ = "career_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    target_role: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    secondary_roles: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_domains: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    preferred_modes: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)  # remote/online/offline/hybrid
    preferred_locations: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    open_to_relocation: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    min_match_alert_score: Mapped[int] = mapped_column(Integer, default=60, nullable=False)

    user: Mapped["User"] = relationship(back_populates="career_preference")


# ---------------------------------------------------------------------------
# Skills, Projects, Certificates & Learning Roadmap
# ---------------------------------------------------------------------------

class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    category: Mapped[str] = mapped_column(String(80), default="technical", nullable=False)


class StudentSkill(Base, TimestampMixin):
    __tablename__ = "student_skills"
    __table_args__ = (UniqueConstraint("user_id", "skill_id", name="uq_user_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id", ondelete="CASCADE"), nullable=False)
    proficiency: Mapped[str] = mapped_column(String(40), default="intermediate", nullable=False)  # beginner|intermediate|advanced
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)  # learning|completed
    source: Mapped[str] = mapped_column(String(60), default="profile", nullable=False)

    user: Mapped["User"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship()


class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tech_stack: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    repo_url: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    live_url: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="completed", nullable=False)  # in_progress|completed
    completed_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    user: Mapped["User"] = relationship(back_populates="projects")


class Certificate(Base, TimestampMixin):
    __tablename__ = "certificates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    issuer: Mapped[str] = mapped_column(String(180), nullable=False)
    issue_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    credential_url: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    skills_covered: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    user: Mapped["User"] = relationship(back_populates="certificates")


class RoadmapItem(Base, TimestampMixin):
    __tablename__ = "roadmap_items"
    __table_args__ = (UniqueConstraint("user_id", "target_role", "skill_name", name="uq_user_role_roadmap_skill"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role: Mapped[str] = mapped_column(String(160), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phase_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    priority: Mapped[str] = mapped_column(String(30), default="high", nullable=False)  # high|medium|low
    resource_title: Mapped[Optional[str]] = mapped_column(String(220), nullable=True)
    resource_url: Mapped[Optional[str]] = mapped_column(String(400), nullable=True)
    estimated_hours: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="roadmap_items")


# ---------------------------------------------------------------------------
# Opportunities Core + Subtype Tables
# ---------------------------------------------------------------------------

class Opportunity(Base, TimestampMixin):
    __tablename__ = "opportunities"
    __table_args__ = (
        Index("ix_opp_category_active", "category", "is_active"),
        Index("ix_opp_deadline", "deadline"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(200), unique=True, nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    # job | internship | hackathon | scholarship | research | fellowship
    title: Mapped[str] = mapped_column(String(260), nullable=False)
    organization: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    mode: Mapped[str] = mapped_column(String(40), default="online", nullable=False)  # remote|online|offline|hybrid
    location: Mapped[str] = mapped_column(String(180), default="Global / Online", nullable=False)
    required_skills: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    eligibility_text: Mapped[str] = mapped_column(Text, default="Check official program page for current eligibility.", nullable=False)
    min_cgpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    eligible_degrees: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    eligible_years: Mapped[List[int]] = mapped_column(JSON, default=list, nullable=False)
    deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    deadline_note: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_name: Mapped[str] = mapped_column(String(180), nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="curated_official", nullable=False)
    # live_api | curated_official | demo_sample
    last_verified_at: Mapped[date] = mapped_column(Date, nullable=False)
    expires_at: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    tags: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    job_detail: Mapped[Optional["Job"]] = relationship(back_populates="opportunity", uselist=False, cascade="all, delete-orphan")
    internship_detail: Mapped[Optional["Internship"]] = relationship(back_populates="opportunity", uselist=False, cascade="all, delete-orphan")
    hackathon_detail: Mapped[Optional["Hackathon"]] = relationship(back_populates="opportunity", uselist=False, cascade="all, delete-orphan")
    scholarship_detail: Mapped[Optional["Scholarship"]] = relationship(back_populates="opportunity", uselist=False, cascade="all, delete-orphan")
    research_detail: Mapped[Optional["ResearchOpportunity"]] = relationship(back_populates="opportunity", uselist=False, cascade="all, delete-orphan")


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True, nullable=False)
    employment_type: Mapped[str] = mapped_column(String(80), default="Full-time", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(80), default="Entry / Graduate", nullable=False)
    salary_info: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    role_family: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)

    opportunity: Mapped["Opportunity"] = relationship(back_populates="job_detail")


class Internship(Base):
    __tablename__ = "internships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True, nullable=False)
    duration: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    stipend_info: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    season: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)

    opportunity: Mapped["Opportunity"] = relationship(back_populates="internship_detail")


class Hackathon(Base):
    __tablename__ = "hackathons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True, nullable=False)
    team_size: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    prize_info: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    themes: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    event_window: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    # Timezone-aware lifecycle & important dates fields
    announced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    registration_deadline_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    event_start_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    event_end_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    result_announced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    event_timezone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    event_status: Mapped[str] = mapped_column(String(30), default="UPCOMING", nullable=False, index=True)
    # UPCOMING | REGISTRATION_CLOSED | ONGOING | COMPLETED | CANCELLED | POSTPONED
    registration_status: Mapped[str] = mapped_column(String(30), default="CHECK_OFFICIAL", nullable=False)
    # NOT_OPEN | OPEN | CLOSED | CHECK_OFFICIAL
    manual_status_override: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    # None (auto) | CANCELLED | POSTPONED
    status_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status_updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    opportunity: Mapped["Opportunity"] = relationship(back_populates="hackathon_detail")


class Scholarship(Base):
    __tablename__ = "scholarships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True, nullable=False)
    award_info: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    required_documents: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    provider_region: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    renewable: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)

    opportunity: Mapped["Opportunity"] = relationship(back_populates="scholarship_detail")


class ResearchOpportunity(Base):
    __tablename__ = "research_opportunities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), unique=True, nullable=False)
    program_type: Mapped[str] = mapped_column(String(80), default="research_internship", nullable=False)
    # research_internship | assistantship | fellowship | university_program | technical_program
    research_area: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    funding_info: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    duration: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    opportunity: Mapped["Opportunity"] = relationship(back_populates="research_detail")


# ---------------------------------------------------------------------------
# Tracking, Recommendations, AI Conversations & Automation
# ---------------------------------------------------------------------------

class SavedOpportunity(Base, TimestampMixin):
    __tablename__ = "saved_opportunities"
    __table_args__ = (UniqueConstraint("user_id", "opportunity_id", name="uq_user_saved_opp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False)
    user_deadline: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="saved_opportunities")
    opportunity: Mapped["Opportunity"] = relationship()


class Application(Base, TimestampMixin):
    __tablename__ = "applications"
    __table_args__ = (UniqueConstraint("user_id", "opportunity_id", name="uq_user_application_opp"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="interested", nullable=False, index=True)
    # interested | saved | applied | interview | selected | rejected
    applied_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    next_step: Mapped[Optional[str]] = mapped_column(String(250), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="applications")
    opportunity: Mapped["Opportunity"] = relationship()


class Recommendation(Base, TimestampMixin):
    __tablename__ = "recommendations"
    __table_args__ = (Index("ix_rec_user_type", "user_id", "rec_type"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rec_type: Mapped[str] = mapped_column(String(40), nullable=False)  # career | opportunity | skill
    target_id: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    score_source: Mapped[str] = mapped_column(String(60), default="hybrid_ml_rule", nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    user: Mapped["User"] = relationship(back_populates="recommendations")


class Conversation(Base, TimestampMixin):
    __tablename__ = "conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), default="New Career Session", nullable=False)

    user: Mapped["User"] = relationship(back_populates="conversations")
    messages: Mapped[List["ConversationMessage"]] = relationship(
        back_populates="conversation", cascade="all, delete-orphan", order_by="ConversationMessage.id"
    )


class ConversationMessage(Base):
    __tablename__ = "conversation_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    mode: Mapped[str] = mapped_column(String(60), default="local_structured", nullable=False)
    # llm_gemini | llm_openai_compatible | local_structured
    agents_invoked: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    links: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation: Mapped["Conversation"] = relationship(back_populates="messages")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("user_id", "dedupe_key", name="uq_notification_dedupe"),
        Index("ix_notif_user_read", "user_id", "is_read"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    # deadline | opportunity_alert | application_update | roadmap_reminder | weekly_report | system
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    action_url: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    severity: Mapped[str] = mapped_column(String(20), default="info", nullable=False)  # info|warning|success
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    dedupe_key: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notifications")


class NotificationPreference(Base, TimestampMixin):
    __tablename__ = "notification_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    deadline_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_reminders: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    opportunity_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    weekly_reports: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    roadmap_reminders: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    deadline_window_days: Mapped[int] = mapped_column(Integer, default=14, nullable=False)
    min_match_score: Mapped[int] = mapped_column(Integer, default=55, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notification_preference")


class AutomationLog(Base):
    __tablename__ = "automation_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    job_name: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    trigger: Mapped[str] = mapped_column(String(40), default="scheduled", nullable=False)  # scheduled|manual|event
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # success|partial|failed|skipped
    items_processed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    notifications_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


# ---------------------------------------------------------------------------
# Security Tokens & Email Reminder Deduplication
# ---------------------------------------------------------------------------

class AuthToken(Base):
    __tablename__ = "auth_tokens"
    __table_args__ = (Index("ix_auth_tokens_user_purpose", "user_id", "purpose"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)  # password_reset | email_verify
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="auth_tokens")


class EmailReminderLog(Base):
    __tablename__ = "email_reminder_logs"
    __table_args__ = (
        UniqueConstraint("user_id", "dedupe_key", name="uq_email_reminder_dedupe"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    dedupe_key: Mapped[str] = mapped_column(String(255), nullable=False)
    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[str] = mapped_column(String(260), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="email_reminder_logs")

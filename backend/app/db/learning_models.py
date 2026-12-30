"""PostgreSQL-compatible SQLAlchemy models for Learning Progress & AI Accuracy Tracking."""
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
# Structured Learning Catalog
# ---------------------------------------------------------------------------

class LearningCourse(Base, TimestampMixin):
    __tablename__ = "learning_courses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    target_role: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    primary_skill: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    difficulty_level: Mapped[str] = mapped_column(String(40), default="beginner", nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="en", nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    modules: Mapped[List["LearningModule"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="LearningModule.order_index"
    )


class LearningModule(Base):
    __tablename__ = "learning_modules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    course: Mapped["LearningCourse"] = relationship(back_populates="modules")
    lessons: Mapped[List["LearningLesson"]] = relationship(
        back_populates="module", cascade="all, delete-orphan", order_by="LearningLesson.order_index"
    )


class LearningLesson(Base):
    __tablename__ = "learning_lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"), nullable=False, index=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("learning_modules.id", ondelete="CASCADE"), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    topic: Mapped[str] = mapped_column(String(140), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    lesson_type: Mapped[str] = mapped_column(String(30), default="lesson", nullable=False)
    # lesson | video | quiz | coding | project
    difficulty_level: Mapped[str] = mapped_column(String(40), default="beginner", nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    video_duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completion_threshold_pct: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    depends_on_lesson_id: Mapped[Optional[int]] = mapped_column(ForeignKey("learning_lessons.id", ondelete="SET NULL"), nullable=True)
    resource_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    resource_source: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    content_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)

    module: Mapped["LearningModule"] = relationship(back_populates="lessons")


class LearningResource(Base, TimestampMixin):
    __tablename__ = "learning_resources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    topic: Mapped[str] = mapped_column(String(160), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(40), default="documentation", nullable=False)
    # documentation | course | video | interactive | guide
    difficulty_level: Mapped[str] = mapped_column(String(40), default="beginner", nullable=False)
    language: Mapped[str] = mapped_column(String(20), default="en", nullable=False)
    target_role: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    source_name: Mapped[str] = mapped_column(String(180), nullable=False)
    original_url: Mapped[str] = mapped_column(String(500), nullable=False)
    estimated_hours: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_verified_at: Mapped[date] = mapped_column(Date, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    relevance_note: Mapped[str] = mapped_column(Text, default="", nullable=False)


# ---------------------------------------------------------------------------
# Student Course / Lesson / Video / Skill Progress
# ---------------------------------------------------------------------------

class StudentCourseProgress(Base, TimestampMixin):
    __tablename__ = "student_course_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_student_course_progress"),
        Index("ix_scp_user_status", "user_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("learning_courses.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="not_started", nullable=False)
    # not_started | in_progress | completed | paused
    completion_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    completed_weight: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    required_weight: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    completed_lessons: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_required_lessons: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_time_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_paused: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    target_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class StudentLessonProgress(Base, TimestampMixin):
    __tablename__ = "student_lesson_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_student_lesson_progress"),
        Index("ix_slp_user_completed", "user_id", "completed"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("learning_lessons.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="not_started", nullable=False)
    # not_started | in_progress | completed
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    display_order: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class VideoWatchProgress(Base, TimestampMixin):
    __tablename__ = "video_watch_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "lesson_id", name="uq_video_watch_progress"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("learning_lessons.id", ondelete="CASCADE"), nullable=False)
    last_position_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=600, nullable=False)
    watched_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completion_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    threshold_pct: Mapped[float] = mapped_column(Float, default=80.0, nullable=False)
    completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    replay_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    progress_source: Mapped[str] = mapped_column(String(80), default="student_player_event", nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class StudentSkillProgress(Base, TimestampMixin):
    __tablename__ = "student_skill_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "skill_name", name="uq_student_skill_progress"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    evidence_level: Mapped[str] = mapped_column(String(50), default="not_entered", nullable=False)
    # not_entered | self_reported | project_evidence | assessment_demonstrated | independently_verified
    proficiency: Mapped[str] = mapped_column(String(40), default="not_started", nullable=False)
    # not_started | in_progress | completed | mastered
    activities_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activities_required: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    best_assessment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    practical_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_mastered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    mastery_note: Mapped[str] = mapped_column(Text, default="", nullable=False)


# ---------------------------------------------------------------------------
# Assessments (Quizzes, Coding Exercises, Rubric Interviews)
# ---------------------------------------------------------------------------

class Assessment(Base, TimestampMixin):
    __tablename__ = "assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    assessment_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    # quiz | coding | interview
    skill_name: Mapped[str] = mapped_column(String(120), index=True, nullable=False)
    lesson_id: Mapped[Optional[int]] = mapped_column(ForeignKey("learning_lessons.id", ondelete="SET NULL"), nullable=True)
    difficulty_level: Mapped[str] = mapped_column(String(40), default="beginner", nullable=False)
    passing_score_pct: Mapped[float] = mapped_column(Float, default=70.0, nullable=False)
    questions_json: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    starter_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    function_name: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    test_cases_json: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    rubric_json: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)


class AssessmentAttempt(Base):
    __tablename__ = "assessment_attempts"
    __table_args__ = (Index("ix_attempt_user_assessment", "user_id", "assessment_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False)
    submitted_payload: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    score_pct: Mapped[float] = mapped_column(Float, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    evaluation_method: Mapped[str] = mapped_column(String(80), nullable=False)
    # deterministic_answer_key | sandboxed_test_cases | predefined_rubric
    feedback_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# Learning Activities, Milestones, Goals & Events
# ---------------------------------------------------------------------------

class LearningActivity(Base):
    __tablename__ = "learning_activities"
    __table_args__ = (Index("ix_activity_user_date", "user_id", "occurred_on"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    activity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    # lesson_completed | video_watched | quiz_submitted | coding_submitted | interview_submitted | study_session
    skill_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    reference_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_pct: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    occurred_on: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class LearningMilestone(Base, TimestampMixin):
    __tablename__ = "learning_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_role: Mapped[str] = mapped_column(String(160), nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    skill_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phase_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="upcoming", nullable=False)
    # completed | current | upcoming | blocked | paused
    depends_on_id: Mapped[Optional[int]] = mapped_column(ForeignKey("learning_milestones.id", ondelete="SET NULL"), nullable=True)
    is_optional: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    estimated_hours: Mapped[float] = mapped_column(Float, default=6.0, nullable=False)
    actual_hours: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    target_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)


class StudentLearningGoal(Base, TimestampMixin):
    __tablename__ = "student_learning_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    weekly_hours_target: Mapped[float] = mapped_column(Float, default=8.0, nullable=False)
    target_completion_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    learning_language: Mapped[str] = mapped_column(String(20), default="en", nullable=False)
    is_paused: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notify_lessons: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_courses: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_milestones: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_weekly_goals: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_behind_target: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_assessments: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_resources: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ProgressEvent(Base):
    """Append-only event ledger guaranteeing duplicate completion prevention."""
    __tablename__ = "progress_events"
    __table_args__ = (
        UniqueConstraint("user_id", "event_key", name="uq_progress_event_key"),
        Index("ix_pe_user_type", "user_id", "event_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_key: Mapped[str] = mapped_column(String(255), nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(120), nullable=False)
    delta_weight: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# ---------------------------------------------------------------------------
# AI Accuracy, Evidence & Model Evaluation Tables
# ---------------------------------------------------------------------------

class RecommendationEvidence(Base, TimestampMixin):
    __tablename__ = "recommendation_evidence"
    __table_args__ = (
        UniqueConstraint("user_id", "rec_type", "target_id", name="uq_rec_evidence"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    rec_type: Mapped[str] = mapped_column(String(40), nullable=False)
    target_id: Mapped[str] = mapped_column(String(160), nullable=False)
    result_title: Mapped[str] = mapped_column(String(220), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_status: Mapped[str] = mapped_column(String(80), default="uncalibrated_hybrid_score", nullable=False)
    confidence_message: Mapped[str] = mapped_column(Text, default="", nullable=False)
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    missing_info_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    model_version: Mapped[str] = mapped_column(String(60), default="v2-hybrid-tfidf-lsa", nullable=False)
    user_feedback: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # helpful | needs_fix
    correction_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class ModelEvaluation(Base):
    __tablename__ = "model_evaluations"
    __table_args__ = (Index("ix_model_eval_group", "metric_group", "evaluated_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[str] = mapped_column(String(160), nullable=False)
    model_version: Mapped[str] = mapped_column(String(60), nullable=False)
    metric_group: Mapped[str] = mapped_column(String(80), nullable=False)
    # career_recommendation | skill_extraction | resume_parsing | quiz_grading |
    # opportunity_verification | resource_availability | user_feedback
    dataset_size: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sufficient_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    methodology: Mapped[str] = mapped_column(Text, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

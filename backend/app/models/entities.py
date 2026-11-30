"""SQLAlchemy ORM models for COSMOSCOPE AI."""

import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    """Registered researcher account."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    preferences: Mapped[Optional["UserPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    research_sessions: Mapped[List["ResearchSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    saved_research: Mapped[List["SavedResearch"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserPreference(Base):
    """Per-user scientific and interface preferences."""

    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    default_cosmology_model: Mapped[str] = mapped_column(String(40), default="Planck18", nullable=False)
    preferred_distance_unit: Mapped[str] = mapped_column(String(20), default="Mpc", nullable=False)
    preferred_mass_unit: Mapped[str] = mapped_column(String(30), default="solar_mass", nullable=False)
    gaia_query_limit: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="preferences")


class ResearchSession(Base):
    """Persisted AI research investigation session."""

    __tablename__ = "research_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    task_type: Mapped[str] = mapped_column(String(64), default="general_astro", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    ai_mode: Mapped[str] = mapped_column(String(32), default="deterministic_fallback", nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), default="deterministic-v1", nullable=False)
    plan_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    methodology: Mapped[str] = mapped_column(Text, default="", nullable=False)
    findings_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    limitations: Mapped[str] = mapped_column(Text, default="", nullable=False)
    sources_json: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="research_sessions")
    messages: Mapped[List["ResearchMessage"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ResearchMessage.created_at",
    )
    tool_executions: Mapped[List["ResearchToolExecution"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="ResearchToolExecution.step_index",
    )
    saved_entries: Mapped[List["SavedResearch"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class ResearchMessage(Base):
    """Message in a research session conversation."""

    __tablename__ = "research_messages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    role: Mapped[str] = mapped_column(String(24), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    session: Mapped["ResearchSession"] = relationship(back_populates="messages")


class ResearchToolExecution(Base):
    """Structured audit record of an agent scientific tool call."""

    __tablename__ = "research_tool_executions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    step_index: Mapped[int] = mapped_column(Integer, nullable=False)
    tool_name: Mapped[str] = mapped_column(String(80), nullable=False)
    input_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    output_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    sources_json: Mapped[List[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="success", nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    session: Mapped["ResearchSession"] = relationship(back_populates="tool_executions")


class SavedResearch(Base):
    """User-bookmarked or curated research investigation in the Research Library."""

    __tablename__ = "saved_research"
    __table_args__ = (UniqueConstraint("user_id", "session_id", name="uq_saved_user_session"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tags_json: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    report_markdown: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="saved_research")
    session: Mapped["ResearchSession"] = relationship(back_populates="saved_entries")

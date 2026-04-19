"""
app/models/swap_request.py – SIM swap request lifecycle model.

A SwapRequest is created when a subscriber initiates or is flagged
for a SIM swap.  Its `status` field is the single source of truth
for the request state machine.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base_mixin import TimestampMixin, UUIDPrimaryKeyMixin


class SwapRequest(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Records a SIM-swap request from initiation through to resolution.

    State machine:
        PENDING → ANALYZING → APPROVED | BLOCKED | PENDING_REVIEW
        PENDING_REVIEW → APPROVED | BLOCKED  (post human review)
        BLOCKED → APPEALED → APPROVED | BLOCKED

    All transitions are recorded in override_logs / audit_logs.
    """

    __tablename__ = "swap_requests"
    __table_args__ = (
        Index("ix_swap_requests_subscriber_id", "subscriber_id"),
        Index("ix_swap_requests_status", "status"),
        Index("ix_swap_requests_risk_score", "risk_score"),
        Index("ix_swap_requests_channel", "request_channel"),
        Index("ix_swap_requests_created_at", "created_at"),
        {
            "comment": "SIM swap request lifecycle records",
        },
    )

    # ── Foreign key ───────────────────────────────────────────
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subscribers.id", ondelete="CASCADE"),
        nullable=False,
    )

    # ── Request metadata ──────────────────────────────────────
    request_channel: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="ussd | ivr | store | api | web | app",
    )
    requester_ip: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    requester_user_agent: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    store_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Retail outlet ID if channel=store"
    )
    agent_id: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True, comment="Call-centre / store agent ID"
    )

    # ── Request Data (Mirroring Schema for Dashboard) ─────────
    msisdn: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    request_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    request_circle: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    device_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    # ── SIM details ───────────────────────────────────────────
    old_iccid: Mapped[Optional[str]] = mapped_column(String(22), nullable=True)
    new_iccid: Mapped[Optional[str]] = mapped_column(String(22), nullable=True)
    swap_reason: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="lost | stolen | damaged | upgrade | other",
    )
    swap_reason_free_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Status & Risk ─────────────────────────────────────────
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        comment="PENDING | ANALYZING | APPROVED | BLOCKED | PENDING_REVIEW | APPEALED",
    )
    risk_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Composite risk score [0.0-100.0] from LangGraph agent",
    )
    risk_tier: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        comment="LOW | MEDIUM | HIGH | CRITICAL",
    )
    auto_decision: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="System auto-decision before any human override",
    )
    auto_decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Agent pipeline output ─────────────────────────────────
    agent_trace: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Full LangGraph agent execution trace (JSON blob)",
    )
    llm_reasoning: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Human-readable LLM reasoning / narrative",
    )
    signals_snapshot: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Snapshot of fraud signals at time of decision",
    )

    # ── KYC verification ──────────────────────────────────────
    kyc_passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    kyc_method: Mapped[Optional[str]] = mapped_column(
        String(30), nullable=True, comment="otp | face_match | pin | biometric"
    )
    kyc_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # ── Timeline ──────────────────────────────────────────────
    analysis_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    analysis_completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    resolution_latency_ms: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True, comment="ms from created_at to resolved_at"
    )

    # ── Human review ─────────────────────────────────────────
    assigned_analyst_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    review_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    escalation_level: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # ── Relationships ─────────────────────────────────────────
    subscriber: Mapped["Subscriber"] = relationship(  # noqa: F821
        "Subscriber", back_populates="swap_requests"
    )
    fraud_signals: Mapped[list["FraudSignal"]] = relationship(  # noqa: F821
        "FraudSignal",
        back_populates="swap_request",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(  # noqa: F821
        "AuditLog",
        back_populates="swap_request",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    override_logs: Mapped[list["OverrideLog"]] = relationship(  # noqa: F821
        "OverrideLog",
        back_populates="swap_request",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    feedback_events: Mapped[list["FeedbackEvent"]] = relationship(  # noqa: F821
        "FeedbackEvent",
        back_populates="swap_request",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<SwapRequest id={self.id} "
            f"msisdn_ref={self.subscriber_id} "
            f"status={self.status} "
            f"risk={self.risk_score}>"
        )

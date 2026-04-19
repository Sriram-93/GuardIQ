"""
app/models/override_log.py – Human-initiated decision overrides.

When an analyst overrides a system/LLM auto-decision (approve, block,
or escalate), an OverrideLog is created.  This table drives the
reinforcement learning feedback loop and the analyst performance dashboard.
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
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base_mixin import TimestampMixin, UUIDPrimaryKeyMixin


class OverrideLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Records a human (or privileged system) override of an automated decision.

    Override types:
    - APPROVE  : Analyst approves a request the system blocked
    - BLOCK    : Analyst blocks a request the system approved
    - ESCALATE : Analyst escalates to a higher tier
    - RELEASE  : Analyst releases a hold / pending-review state
    - ANNOTATE : Analyst adds a note without changing the decision
    """

    __tablename__ = "override_logs"
    __table_args__ = (
        Index("ix_override_logs_swap_request_id", "swap_request_id"),
        Index("ix_override_logs_analyst_id", "analyst_id"),
        Index("ix_override_logs_override_type", "override_type"),
        Index("ix_override_logs_created_at", "created_at"),
        {
            "comment": "Human decision overrides on automated SIM swap dispositions",
        },
    )

    # ── Foreign key ───────────────────────────────────────────
    swap_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("swap_requests.id", ondelete="CASCADE"),
        nullable=False,
    )

    # ── Override details ──────────────────────────────────────
    override_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="APPROVE | BLOCK | ESCALATE | RELEASE | ANNOTATE",
    )
    original_decision: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="The automated decision being overridden",
    )
    original_risk_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Risk score at the time of the auto-decision",
    )
    new_decision: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="The new decision after the override",
    )

    # ── Analyst ───────────────────────────────────────────────
    analyst_id: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Authentication ID of the analyst performing the override",
    )
    analyst_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    analyst_department: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    analyst_ip: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)

    # ── Justification ─────────────────────────────────────────
    reason_code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment=(
            "customer_confirmed | false_positive | insufficient_evidence | "
            "regulatory_requirement | management_directive | other"
        ),
    )
    justification: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Free-text justification (mandatory for all overrides)",
    )
    supporting_evidence: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Links, screenshots, call recordings, etc.",
    )
    signals_reviewed: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Snapshot of which fraud signals were reviewed",
    )

    # ── Approval chain ────────────────────────────────────────
    requires_secondary_approval: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    secondary_approver_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    secondary_approved_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    secondary_rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Impact on model ───────────────────────────────────────
    fed_to_model: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        comment="Whether this override has been consumed by the RL feedback loop",
    )
    fed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    model_version: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="Model version when the override was fed back"
    )

    # ── SLA ───────────────────────────────────────────────────
    time_in_queue_seconds: Mapped[Optional[int]] = mapped_column(
        None,
        nullable=True,
        comment="Seconds the request spent in PENDING_REVIEW before this override",
    )

    # ── Relationships ─────────────────────────────────────────
    swap_request: Mapped["SwapRequest"] = relationship(  # noqa: F821
        "SwapRequest", back_populates="override_logs"
    )

    def __repr__(self) -> str:
        return (
            f"<OverrideLog id={self.id} "
            f"type={self.override_type} "
            f"analyst={self.analyst_id}>"
        )

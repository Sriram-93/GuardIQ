"""
app/models/feedback_event.py – Outcome feedback for model improvement.

FeedbackEvent records the ground-truth outcome of a swap request
(confirmed fraud / legitimate) and captures any user/analyst
satisfaction rating.  This table feeds the GuardIQ reinforcement
learning and model-evaluation pipeline.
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
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base_mixin import TimestampMixin, UUIDPrimaryKeyMixin


class FeedbackEvent(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Ground-truth outcome + satisfaction signal for a swap request.

    Feedback sources:
    - analyst   : Analyst labels outcome after investigation
    - subscriber : Customer reports whether the swap was legitimate
    - automated  : Downstream system confirms fraud (e.g. chargeback)
    - model      : Self-evaluated by the LLM re-assessment agent
    """

    __tablename__ = "feedback_events"
    __table_args__ = (
        Index("ix_feedback_events_swap_request_id", "swap_request_id"),
        Index("ix_feedback_events_subscriber_id", "subscriber_id"),
        Index("ix_feedback_events_outcome", "outcome"),
        Index("ix_feedback_events_source", "feedback_source"),
        Index("ix_feedback_events_created_at", "created_at"),
        {
            "comment": "Ground-truth outcome feedback events for model improvement",
        },
    )

    # ── Foreign keys ──────────────────────────────────────────
    swap_request_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("swap_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    subscriber_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subscribers.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ── Feedback source ───────────────────────────────────────
    feedback_source: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="analyst | subscriber | automated | model",
    )
    submitted_by: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="User ID / system name providing the feedback",
    )

    # ── Outcome (ground truth) ────────────────────────────────
    outcome: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        comment=(
            "confirmed_fraud | legitimate | false_positive | "
            "false_negative | inconclusive"
        ),
    )
    outcome_confidence: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Submitter's confidence in the outcome label [0.0-1.0]",
    )
    outcome_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Model decision alignment ──────────────────────────────
    model_decision_at_time: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        comment="The automated decision that was in effect (APPROVED | BLOCKED)",
    )
    model_risk_score_at_time: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, comment="Risk score at the time of the original decision"
    )
    decision_was_correct: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        comment="True if the model decision matches the ground-truth outcome",
    )

    # ── Model performance labels ──────────────────────────────
    # Set by the RL pipeline consumer
    tp: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, comment="True Positive")
    fp: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, comment="False Positive")
    tn: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, comment="True Negative")
    fn: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, comment="False Negative")

    # ── Financial impact ──────────────────────────────────────
    estimated_loss_amount: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Estimated financial loss if fraud went undetected (local currency)",
    )
    currency_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    loss_prevented: Mapped[Optional[bool]] = mapped_column(
        Boolean, nullable=True, comment="True if GuardIQ's block prevented the loss"
    )

    # ── Subscriber / customer satisfaction ────────────────────
    subscriber_satisfaction_score: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Optional CSAT score [1-5] from subscriber survey",
    )
    subscriber_complaint_raised: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    subscriber_complaint_resolved: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    # ── Delay tracking ────────────────────────────────────────
    days_to_confirm: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Calendar days between swap_request resolution and this feedback",
    )

    # ── RL pipeline ───────────────────────────────────────────
    processed_by_rl: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    rl_processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    training_batch_id: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="ID of the model training batch this feedback was included in",
    )

    # ── Extra ─────────────────────────────────────────────────
    raw_feedback_payload: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Original webhook / form payload from the feedback source",
    )

    # ── Relationships ─────────────────────────────────────────
    swap_request: Mapped["SwapRequest"] = relationship(  # noqa: F821
        "SwapRequest", back_populates="feedback_events"
    )

    def __repr__(self) -> str:
        return (
            f"<FeedbackEvent id={self.id} "
            f"outcome={self.outcome} "
            f"source={self.feedback_source}>"
        )

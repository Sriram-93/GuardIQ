"""
app/models/fraud_signal.py – Individual fraud signal observations.

Each FraudSignal is a discrete piece of evidence contributing to
the overall risk score of a SwapRequest.  Signals come from multiple
detection engines: velocity checks, geolocation anomalies, device
fingerprinting, dark-web alerts, etc.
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


class FraudSignal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    A single fraud indicator detected for a swap request or subscriber.

    Each signal has:
    - a `signal_type` identifying its category
    - a `severity` [0.0-1.0] expressing how strong the indication is
    - a `weight` used by the scoring engine (can vary by model version)
    - optional `raw_data` for full payload (JSONB)

    Multiple signals per swap_request are aggregated by the
    LangGraph RiskScoringAgent into a composite risk score.
    """

    __tablename__ = "fraud_signals"
    __table_args__ = (
        Index("ix_fraud_signals_subscriber_id", "subscriber_id"),
        Index("ix_fraud_signals_swap_request_id", "swap_request_id"),
        Index("ix_fraud_signals_signal_type", "signal_type"),
        Index("ix_fraud_signals_severity", "severity"),
        Index("ix_fraud_signals_is_confirmed", "is_confirmed"),
        Index("ix_fraud_signals_created_at", "created_at"),
        {
            "comment": "Individual fraud indicator observations",
        },
    )

    # ── Foreign keys ──────────────────────────────────────────
    subscriber_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subscribers.id", ondelete="CASCADE"),
        nullable=False,
    )
    swap_request_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("swap_requests.id", ondelete="CASCADE"),
        nullable=True,
        comment="Null for account-level signals not tied to a specific request",
    )

    # ── Signal classification ─────────────────────────────────
    signal_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment=(
            "velocity_spike | geo_anomaly | device_mismatch | "
            "dark_web_exposure | unusual_hour | social_engineering_pattern | "
            "repeated_kyc_failure | new_number_port | account_takeover_pattern | "
            "call_forwarding_active | high_value_transaction_pre_swap | other"
        ),
    )
    signal_category: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="behavioral",
        comment="behavioral | network | identity | environmental | intelligence",
    )
    signal_source: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="internal_rules | ml_model | external_api | manual | llm_agent",
    )

    # ── Scoring ───────────────────────────────────────────────
    severity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        comment="Signal severity [0.0 = benign, 1.0 = critical]",
    )
    weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=1.0,
        comment="Weight applied during composite risk score calculation",
    )
    contribution_score: Mapped[Optional[float]] = mapped_column(
        Float,
        nullable=True,
        comment="Computed contribution = severity × weight (filled by scorer)",
    )

    # ── Evidence ──────────────────────────────────────────────
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Human-readable description of the signal",
    )
    raw_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Full raw payload from the signal source",
    )
    evidence_url: Mapped[Optional[str]] = mapped_column(
        String(2048),
        nullable=True,
        comment="Link to external evidence (e.g. dark-web alert URL)",
    )

    # ── Observed values ────────────────────────────────────────
    observed_value: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="The concrete value that triggered the signal, e.g. '12 swaps/24h'",
    )
    baseline_value: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="Expected / normal value for comparison",
    )

    # ── Geolocation ───────────────────────────────────────────
    geo_country: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    geo_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    geo_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    geo_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ── Disposition ───────────────────────────────────────────
    is_confirmed: Mapped[Optional[bool]] = mapped_column(
        Boolean,
        nullable=True,
        comment="True=confirmed fraud, False=false positive, None=unknown",
    )
    confirmed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmed_by: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Analyst ID or system that confirmed/dismissed the signal",
    )
    false_positive_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Relationships ─────────────────────────────────────────
    subscriber: Mapped["Subscriber"] = relationship(  # noqa: F821
        "Subscriber", back_populates="fraud_signals"
    )
    swap_request: Mapped[Optional["SwapRequest"]] = relationship(  # noqa: F821
        "SwapRequest", back_populates="fraud_signals"
    )

    def __repr__(self) -> str:
        return (
            f"<FraudSignal id={self.id} "
            f"type={self.signal_type} "
            f"severity={self.severity:.2f}>"
        )

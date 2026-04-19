"""
app/models/subscriber.py – Telecom subscriber profile.

Tracks subscriber identity, account-level behavioural baselines,
and risk metadata.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

import sqlalchemy as sa
from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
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


class Subscriber(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents a telecom subscriber enrolled in GuardIQ monitoring.

    Each subscriber has a single MSISDN (mobile number) and is
    associated with zero-or-more swap_requests, fraud_signals,
    and audit_logs.
    """

    __tablename__ = "subscribers"
    __table_args__ = (
        Index("ix_subscribers_msisdn", "msisdn", unique=True),
        Index("ix_subscribers_account_number", "account_number", unique=True),
        Index("ix_subscribers_id_number", "id_number"),
        Index("ix_subscribers_risk_tier", "risk_tier"),
        Index("ix_subscribers_created_at", "created_at"),
        {
            "comment": "Telecom subscriber profiles and behavioural baselines",
        },
    )

    # ── Identity ──────────────────────────────────────────────
    msisdn: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="E.164 mobile number, e.g. +27821234567",
    )
    account_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Operator account number",
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    id_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="national_id",
        comment="national_id | passport | alien_id",
    )
    id_number: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Government-issued ID number (hashed in prod)",
    )
    date_of_birth: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(254), nullable=True)
    alternate_phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # ── Location Baseline ─────────────────────────────────────
    home_city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    home_circle: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # ── SIM / Network state ───────────────────────────────────
    iccid: Mapped[Optional[str]] = mapped_column(
        String(22),
        nullable=True,
        comment="Current SIM card ICCID (20-22 digits)",
    )
    imsi: Mapped[Optional[str]] = mapped_column(
        String(15),
        nullable=True,
        comment="International Mobile Subscriber Identity",
    )
    operator_code: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="MNO/MVNO code, e.g. ZA-MTN",
    )
    network_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="4G",
        comment="2G | 3G | 4G | 5G",
    )

    # ── Account status ────────────────────────────────────────
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_blocked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    blocked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    blocked_reason: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    # ── Behavioural baseline ──────────────────────────────────
    # Populated / updated by the ML pipeline after each transaction
    typical_swap_frequency_days: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True, comment="Average days between legitimate SIM swaps"
    )
    typical_location_country: Mapped[Optional[str]] = mapped_column(
        String(2), nullable=True, comment="ISO-3166-1 alpha-2 country code"
    )
    typical_contact_channel: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="ussd | ivr | store | app | web"
    )
    last_known_device_fingerprint: Mapped[Optional[str]] = mapped_column(
        String(64), nullable=True
    )
    behaviour_profile: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="JSON blob of ML-derived behavioural features",
    )

    # ── Risk ──────────────────────────────────────────────────
    risk_tier: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="LOW",
        comment="LOW | MEDIUM | HIGH | CRITICAL",
    )
    lifetime_risk_score: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0, comment="Rolling average risk score [0-100]"
    )
    total_swap_requests: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    confirmed_fraud_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_balance: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # ── Subscription metadata ─────────────────────────────────
    subscription_start_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    contract_type: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, comment="prepaid | postpaid | hybrid"
    )
    kyc_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    kyc_verified_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # ── Extra metadata ────────────────────────────────────────
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata",
        JSONB,
        nullable=True,
        comment="Extensible key-value store for operator-specific fields",
    )

    # ── Relationships (back-populated in Phase 2+) ─────────────
    swap_requests: Mapped[list["SwapRequest"]] = relationship(  # noqa: F821
        "SwapRequest",
        back_populates="subscriber",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    fraud_signals: Mapped[list["FraudSignal"]] = relationship(  # noqa: F821
        "FraudSignal",
        back_populates="subscriber",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(  # noqa: F821
        "AuditLog",
        back_populates="subscriber",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Subscriber id={self.id} msisdn={self.msisdn} tier={self.risk_tier}>"

"""
app/models/audit_log.py – Immutable audit trail for every system event.

AuditLog entries are append-only and capture WHO did WHAT to WHICH
entity, WHEN, and from WHERE.  They provide the forensic record
required for regulatory compliance and incident investigation.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    DateTime,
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


class AuditLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Immutable audit log entry.

    Each row represents one atomic event in the system.
    No UPDATE or DELETE operations should ever touch this table.
    Use PostgreSQL row-level security / table-level GRANT to enforce.
    """

    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("ix_audit_logs_subscriber_id", "subscriber_id"),
        Index("ix_audit_logs_swap_request_id", "swap_request_id"),
        Index("ix_audit_logs_event_type", "event_type"),
        Index("ix_audit_logs_actor_id", "actor_id"),
        Index("ix_audit_logs_created_at", "created_at"),
        Index("ix_audit_logs_entity_type_entity_id", "entity_type", "entity_id"),
        {
            "comment": "Append-only audit trail for all system events",
        },
    )

    # ── Optional FK to Subscriber ─────────────────────────────
    subscriber_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subscribers.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Optional FK to SwapRequest ──────────────────────────────
    swap_request_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("swap_requests.id", ondelete="SET NULL"),
        nullable=True,
    )

    # ── Event classification ──────────────────────────────────
    event_type: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        comment=(
            "swap_request.created | swap_request.approved | swap_request.blocked | "
            "swap_request.pending_review | subscriber.blocked | subscriber.unblocked | "
            "fraud_signal.detected | override.applied | feedback.submitted | "
            "agent.analysis_started | agent.analysis_completed | "
            "kyc.passed | kyc.failed | rate_limit.triggered | system.error"
        ),
    )
    event_category: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="system",
        comment="system | user | agent | compliance",
    )
    severity: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="INFO",
        comment="DEBUG | INFO | WARNING | ERROR | CRITICAL",
    )

    # ── Actor (who caused the event) ──────────────────────────
    actor_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="system | analyst | admin | api_client | agent | subscriber",
    )
    actor_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="User ID / service name / agent name",
    )
    actor_ip: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    actor_user_agent: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)

    # ── Entity (what was affected) ────────────────────────────
    entity_type: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="subscribers | swap_requests | fraud_signals | …",
    )
    entity_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="UUID or identifier of the affected entity",
    )

    # ── Event data ────────────────────────────────────────────
    summary: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Short human-readable event description",
    )
    before_state: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Entity state snapshot before the event",
    )
    after_state: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Entity state snapshot after the event",
    )
    extra_data: Mapped[Optional[dict]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Any additional structured data relevant to the event",
    )

    # ── Tracing ───────────────────────────────────────────────
    request_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        comment="HTTP X-Request-ID for correlation with API logs",
    )
    correlation_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        comment="LangGraph thread / run ID for agent correlation",
    )

    # ── Retention ─────────────────────────────────────────────
    retention_policy: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="7_years",
        comment="Retention policy tag; used by archival jobs",
    )

    # ── Relationships ─────────────────────────────────────────
    subscriber: Mapped[Optional["Subscriber"]] = relationship(  # noqa: F821
        "Subscriber", back_populates="audit_logs"
    )
    swap_request: Mapped[Optional["SwapRequest"]] = relationship(  # noqa: F821
        "SwapRequest", back_populates="audit_logs"
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog id={self.id} "
            f"event={self.event_type} "
            f"actor={self.actor_id}>"
        )

"""Shared column mixins: every table gets a UUID string primary key (portable across Postgres/SQLite)
and created_at/updated_at timestamps. Tenant-scoped tables also mix in OrgScopedMixin for the org_id FK.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, declared_attr, mapped_column


def new_uuid() -> str:
    return str(uuid.uuid4())


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class IdMixin:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class OrgScopedMixin:
    """Every tenant-owned row carries org_id - every query in this codebase MUST filter by it.
    See app/core/tenancy.py for the one helper that's supposed to make that hard to forget."""

    @declared_attr
    def org_id(cls) -> Mapped[str]:  # noqa: N805
        return mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)

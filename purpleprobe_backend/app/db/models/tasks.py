"""Task = one goal-driven engagement (matches the Angular Task model). Finding and DiscoverItem both
belong to a task; severity counts and token totals are recomputed from child rows rather than stored
redundantly, so they can never drift from the findings/usage that produced them.
"""
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.mixins import IdMixin, OrgScopedMixin, TimestampMixin

TASK_STATUSES = ("queued", "running", "paused", "done")
SEVERITIES = ("critical", "high", "medium", "low")
FINDING_STATUSES = ("pending", "confirmed", "ignored", "fixed")


class Task(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "tasks"

    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    target: Mapped[str] = mapped_column(String(255), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    progress_done: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    progress_total: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    llm_profile_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("llm_profiles.id", ondelete="SET NULL"), nullable=True)
    starred: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tokens_in: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tokens_out: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tokens_cache: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    findings: Mapped[list["Finding"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    discover_items: Mapped[list["DiscoverItem"]] = relationship(back_populates="task", cascade="all, delete-orphan")


class Finding(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "findings"

    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    severity: Mapped[str] = mapped_column(String(10), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    asset: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    type: Mapped[str] = mapped_column(String(120), nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    task: Mapped["Task"] = relationship(back_populates="findings")


class DiscoverItem(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "discover_items"

    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # subdomain|port|service|endpoint|credential|secret
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)

    task: Mapped["Task"] = relationship(back_populates="discover_items")

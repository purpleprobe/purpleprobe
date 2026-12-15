"""Guardrails: InterceptRule is matched before every tool call (see app/engine/guard.py), Approval is
what a rule with policy="ask" produces, LogEntry is the raw backend event stream shown in System > Logs.
"""
from sqlalchemy import Boolean, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import IdMixin, OrgScopedMixin, TimestampMixin


class InterceptRule(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "intercept_rules"

    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    target: Mapped[str] = mapped_column(String(10), nullable=False)  # input|output|command
    match_type: Mapped[str] = mapped_column(String(10), nullable=False)  # regex|string|glob
    pattern: Mapped[str] = mapped_column(String(500), nullable=False)
    policy: Mapped[str] = mapped_column(String(10), nullable=False, default="ask")  # allow|ask|deny
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class Approval(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "approvals"

    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    agent: Mapped[str] = mapped_column(String(160), nullable=False)
    command: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="pending")  # pending|approved|denied
    rule_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("intercept_rules.id", ondelete="SET NULL"), nullable=True)
    # The planner's proposed action (see app/engine/orchestrator.py _decide_next_actions), so approving/
    # denying it in the UI can resume the exact same action instead of asking the LLM to decide again.
    action_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    consumed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class LogEntry(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "log_entries"

    source: Mapped[str] = mapped_column(String(80), nullable=False)
    level: Mapped[str] = mapped_column(String(10), nullable=False, default="info")  # info|warn|error
    message: Mapped[str] = mapped_column(Text, nullable=False)

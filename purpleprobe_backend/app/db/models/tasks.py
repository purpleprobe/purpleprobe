"""Task = one goal-driven engagement (matches the Angular Task model). Finding and DiscoverItem both
belong to a task; severity counts and token totals are recomputed from child rows rather than stored
redundantly, so they can never drift from the findings/usage that produced them.

Goal/FindingCase/FindingRetest are the Phase 2 workflow additions (app/engine/orchestrator.py):
- Goal: one sub-goal the task's goal was decomposed into, with its own pass/fail criterion.
- FindingCase: an operator-confirmed group of findings judged to be the same underlying issue.
- FindingRetest: one verification run against an already-recorded finding (reproduced/fixed/inconclusive).

TaskSchedule is the Phase 5 recurring-mission addition (app/engine/scheduler.py): a template the
background poller turns into a brand new Task every time it fires - scoped down from ARTEX's 6 trigger
types (scheduler.go) to the two time-based ones (interval/calendar).
"""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.mixins import IdMixin, OrgScopedMixin, TimestampMixin

TASK_STATUSES = ("queued", "running", "paused", "done")
SEVERITIES = ("critical", "high", "medium", "low")
FINDING_STATUSES = ("pending", "confirmed", "ignored", "fixed")
GOAL_STATUSES = ("pending", "met")
FINDING_CASE_STATUSES = ("open", "closed")
SCHEDULE_KINDS = ("interval", "calendar")
RETEST_VERDICTS = ("reproduced", "fixed", "inconclusive")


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
    # Phase 3 context compaction (app/engine/orchestrator.py _maybe_compact_history): a running summary
    # of older tool-run history, plus how many ToolRun rows it already covers, so planning prompts see a
    # short digest instead of every raw tool output once the history gets long.
    context_digest: Mapped[str | None] = mapped_column(Text, nullable=True)
    context_digest_covers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    findings: Mapped[list["Finding"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    discover_items: Mapped[list["DiscoverItem"]] = relationship(back_populates="task", cascade="all, delete-orphan")
    goals: Mapped[list["Goal"]] = relationship(back_populates="task", cascade="all, delete-orphan", order_by="Goal.order")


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
    # What actually produced this finding, so "Retest" can re-run the exact same check for real
    # (app/engine/orchestrator.py retest_finding) - None for findings recorded before Phase 2.
    source_tool: Mapped[str | None] = mapped_column(String(40), nullable=True)  # sqlmap|http_probe
    source_command: Mapped[str | None] = mapped_column(Text, nullable=True)
    case_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("finding_cases.id", ondelete="SET NULL"), nullable=True, index=True)

    task: Mapped["Task"] = relationship(back_populates="findings")
    case: Mapped["FindingCase | None"] = relationship(back_populates="members")
    retests: Mapped[list["FindingRetest"]] = relationship(back_populates="finding", cascade="all, delete-orphan", order_by="FindingRetest.created_at")


class DiscoverItem(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "discover_items"

    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # subdomain|port|service|endpoint|credential|secret
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    detail: Mapped[str] = mapped_column(Text, nullable=False)

    task: Mapped["Task"] = relationship(back_populates="discover_items")


class Goal(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """One sub-goal the task's free-text goal was decomposed into (app/engine/orchestrator.py
    _decompose_goals). Only created when a working LLM profile was available at task start - without one,
    a task has no Goal rows and finishes purely on the action budget/planner "finish", as before Phase 2."""

    __tablename__ = "goals"

    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    criterion: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="pending")  # pending|met
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")  # why it was judged met

    task: Mapped["Task"] = relationship(back_populates="goals")


class FindingCase(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """An operator-confirmed group of findings judged to be the same underlying issue (app/api/routers/
    findings.py merge_findings) - the scoped-down, human-approved version of ARTEX's autonomous finding
    dedup/merge workflow (agent/finding_cases.go)."""

    __tablename__ = "finding_cases"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(10), nullable=False, default="open")  # open|closed

    members: Mapped[list["Finding"]] = relationship(back_populates="case")


class FindingRetest(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """One verification run against an already-recorded finding (app/engine/orchestrator.py
    retest_finding) - mirrors ARTEX's retester.go verdict rules (reproduced/fixed/inconclusive)."""

    __tablename__ = "finding_retests"

    finding_id: Mapped[str] = mapped_column(String(36), ForeignKey("findings.id", ondelete="CASCADE"), nullable=False, index=True)
    verdict: Mapped[str] = mapped_column(String(20), nullable=False)  # reproduced|fixed|inconclusive
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")
    command: Mapped[str] = mapped_column(Text, nullable=False, default="")

    finding: Mapped["Finding"] = relationship(back_populates="retests")


class TaskSchedule(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """A recurring mission template. The poller (app/engine/scheduler.py) creates a real new Task from
    this exact definition every time it fires - the same as submitting the "Launch mission" form - and
    advances next_run_at. kind="interval" fires every interval_minutes from the last run; kind="calendar"
    fires at time_of_day (UTC, "HH:MM") on weekday (0=Monday..6=Sunday, None=every day)."""

    __tablename__ = "task_schedules"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    target: Mapped[str] = mapped_column(String(255), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    llm_profile_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("llm_profiles.id", ondelete="SET NULL"), nullable=True)
    kind: Mapped[str] = mapped_column(String(10), nullable=False, default="interval")  # interval|calendar
    interval_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 0=Monday..6=Sunday; None=every day (calendar only)
    time_of_day: Mapped[str | None] = mapped_column(String(5), nullable=True)  # "HH:MM", UTC (calendar only)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    run_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

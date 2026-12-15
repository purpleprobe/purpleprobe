from datetime import datetime

from pydantic import field_validator

from app.schemas.common import CamelModel
from app.core.validation import validate_target, sanitize_goal


class TaskProgress(CamelModel):
    done: int
    total: int


class SeverityCounts(CamelModel):
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class TaskCreate(CamelModel):
    company_id: str
    title: str
    target: str
    goal: str
    llm_profile_id: str | None = None

    @field_validator("target")
    @classmethod
    def validate_target_format(cls, v: str) -> str:
        """HIGH-03 fix: Validate target to prevent command injection."""
        return validate_target(v)

    @field_validator("goal")
    @classmethod
    def validate_goal_format(cls, v: str) -> str:
        """Sanitize goal input."""
        return sanitize_goal(v)

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        """Validate title length and content."""
        if not v or len(v) > 255:
            raise ValueError("Title must be between 1 and 255 characters")
        return v.strip()


class TaskOut(CamelModel):
    id: str
    code: str
    title: str
    target: str
    goal: str
    status: str
    progress: TaskProgress
    severity_counts: SeverityCounts
    llm_profile: str | None
    started_at: datetime
    last_activity_at: datetime
    starred: bool
    tokens_in: int
    tokens_out: int
    tokens_cache: int


class TaskStatusUpdate(CamelModel):
    status: str  # queued|running|paused|done


class TaskDeletionPreview(CamelModel):
    """Preview of what will be deleted when a task is removed."""
    task_id: str
    task_code: str
    task_title: str
    findings_count: int
    conversations_count: int
    tool_runs_count: int
    discover_items_count: int
    warnings: list[str]


class TaskDeletionResult(CamelModel):
    """Result after deleting a task."""
    success: bool
    message: str
    deleted_task_id: str
    deleted_task_code: str
    deleted_findings_count: int


class FindingOut(CamelModel):
    id: str
    task_id: str
    task_code: str
    severity: str
    name: str
    summary: str
    asset: str
    status: str
    type: str
    evidence_count: int
    time: datetime
    source_tool: str | None = None
    case_id: str | None = None


class FindingStatusUpdate(CamelModel):
    status: str  # pending|confirmed|ignored|fixed


class GoalOut(CamelModel):
    id: str
    task_id: str
    order: int
    text: str
    criterion: str
    status: str  # pending|met
    evidence: str


class FindingRetestOut(CamelModel):
    id: str
    finding_id: str
    verdict: str  # reproduced|fixed|inconclusive
    summary: str
    evidence: str
    command: str
    time: datetime


class FindingCaseOut(CamelModel):
    id: str
    title: str
    summary: str
    status: str  # open|closed
    member_count: int
    severity_counts: SeverityCounts
    created_at: datetime


class FindingCaseMergeIn(CamelModel):
    finding_ids: list[str]
    title: str
    summary: str = ""

    @field_validator("finding_ids")
    @classmethod
    def validate_finding_ids(cls, v: list[str]) -> list[str]:
        if len(set(v)) < 2:
            raise ValueError("A case needs at least 2 distinct findings - merging a single finding does nothing")
        return v

    @field_validator("title")
    @classmethod
    def validate_title(cls, v: str) -> str:
        if not v.strip() or len(v) > 255:
            raise ValueError("Title must be between 1 and 255 characters")
        return v.strip()


class FindingCaseSuggestion(CamelModel):
    finding_ids: list[str]
    reason: str


class ReportOut(CamelModel):
    markdown: str


class DiscoverItemOut(CamelModel):
    id: str
    task_id: str
    type: str
    title: str
    detail: str
    time: datetime

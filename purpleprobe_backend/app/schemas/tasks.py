from datetime import datetime

from app.schemas.common import CamelModel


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


class FindingStatusUpdate(CamelModel):
    status: str  # pending|confirmed|ignored|fixed


class DiscoverItemOut(CamelModel):
    id: str
    task_id: str
    type: str
    title: str
    detail: str
    time: datetime

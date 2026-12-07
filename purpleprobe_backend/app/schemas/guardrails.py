from datetime import datetime

from app.schemas.common import CamelModel


class InterceptRuleIn(CamelModel):
    name: str
    target: str  # input|output|command
    match_type: str  # regex|string|glob
    pattern: str
    policy: str  # allow|ask|deny
    priority: int = 10
    enabled: bool = True


class InterceptRuleOut(InterceptRuleIn):
    id: str


class ApprovalOut(CamelModel):
    id: str
    time: datetime
    agent: str
    task_code: str
    command: str
    reason: str
    status: str


class ApprovalDecision(CamelModel):
    approve: bool


class LogEntryOut(CamelModel):
    id: str
    time: datetime
    source: str
    level: str
    message: str

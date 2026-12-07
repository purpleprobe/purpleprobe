from datetime import datetime

from pydantic import field_validator

from app.schemas.common import CamelModel
from app.core.validation import validate_regex_pattern


class InterceptRuleIn(CamelModel):
    name: str
    target: str  # input|output|command
    match_type: str  # regex|string|glob
    pattern: str
    policy: str  # allow|ask|deny
    priority: int = 10
    enabled: bool = True

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        """Validate target is one of the allowed values."""
        allowed = {"input", "output", "command"}
        if v not in allowed:
            raise ValueError(f"Target must be one of: {', '.join(allowed)}")
        return v

    @field_validator("match_type")
    @classmethod
    def validate_match_type(cls, v: str) -> str:
        """Validate match_type is one of the allowed values."""
        allowed = {"regex", "string", "glob"}
        if v not in allowed:
            raise ValueError(f"Match type must be one of: {', '.join(allowed)}")
        return v

    @field_validator("policy")
    @classmethod
    def validate_policy(cls, v: str) -> str:
        """Validate policy is one of the allowed values."""
        allowed = {"allow", "ask", "deny"}
        if v not in allowed:
            raise ValueError(f"Policy must be one of: {', '.join(allowed)}")
        return v

    @field_validator("pattern")
    @classmethod
    def validate_pattern_safety(cls, v: str, info) -> str:
        """HIGH-04 fix: Validate regex patterns to prevent ReDoS."""
        match_type = info.data.get("match_type")
        if match_type == "regex":
            return validate_regex_pattern(v)
        if not v or len(v) > 500:
            raise ValueError("Pattern must be between 1 and 500 characters")
        return v

    @field_validator("priority")
    @classmethod
    def validate_priority(cls, v: int) -> int:
        """Validate priority is in reasonable range."""
        if v < 0 or v > 1000:
            raise ValueError("Priority must be between 0 and 1000")
        return v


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

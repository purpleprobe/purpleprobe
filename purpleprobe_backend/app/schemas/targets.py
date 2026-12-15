from datetime import datetime
import ipaddress

from pydantic import field_validator

from app.core.validation import validate_target
from app.schemas.common import CamelModel

SCOPE_KINDS = {"domain", "ip", "cidr", "url"}
_DANGEROUS_CHARS = (';', '|', '&', '$', '`', '\n', '\r', '\0', '>', '<', '(', ')', '{', '}')


class ScopeRuleIn(CamelModel):
    kind: str  # domain|ip|cidr|url
    value: str
    reason: str | None = None

    @field_validator("kind")
    @classmethod
    def validate_kind(cls, v: str) -> str:
        if v not in SCOPE_KINDS:
            raise ValueError(f"kind must be one of: {', '.join(sorted(SCOPE_KINDS))}")
        return v

    @field_validator("value")
    @classmethod
    def validate_value(cls, v: str, info) -> str:
        # Ends up inside tool commands (app/engine/orchestrator.py) exactly like a task target does,
        # so it gets the same injection-safety checks (HIGH-03) - plus a CIDR-specific check, since
        # validate_target only understands single hosts/URLs, not ranges.
        v = v.strip()
        if not v or len(v) > 500:
            raise ValueError("Value must be between 1 and 500 characters")
        for char in _DANGEROUS_CHARS:
            if char in v:
                raise ValueError(f"Value contains invalid character: {char}")
        if info.data.get("kind") == "cidr":
            try:
                ipaddress.ip_network(v, strict=False)
            except ValueError as exc:
                raise ValueError("Value must be a valid CIDR range, e.g. 10.0.0.0/24") from exc
            return v
        return validate_target(v)


class ScopeRuleOut(ScopeRuleIn):
    id: str


class CompanyCreate(CamelModel):
    name: str
    scope: list[ScopeRuleIn] = []


class CompanyOut(CamelModel):
    id: str
    name: str
    asset_count: int
    scope: list[str]
    scope_rules: list[ScopeRuleOut] = []


class AssetOut(CamelModel):
    id: str
    kind: str
    value: str
    company_id: str
    tested: bool
    discovered_at: datetime
    port: int | None = None
    service: str | None = None


class CompanyDeletionPreview(CamelModel):
    """Preview of what will be deleted when a company is removed."""
    company_id: str
    company_name: str
    assets_count: int
    scope_rules_count: int
    tasks_count: int
    findings_count: int
    warnings: list[str]


class CompanyDeletionResult(CamelModel):
    """Result after deleting a company."""
    success: bool
    message: str
    deleted_company_id: str
    deleted_company_name: str
    deleted_assets_count: int
    deleted_tasks_count: int
    deleted_findings_count: int

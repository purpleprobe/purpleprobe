from datetime import datetime

from app.schemas.common import CamelModel


class ScopeRuleIn(CamelModel):
    kind: str  # domain|ip|cidr|url
    value: str
    reason: str | None = None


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

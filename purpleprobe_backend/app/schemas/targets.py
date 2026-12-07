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

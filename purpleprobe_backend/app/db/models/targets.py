"""Company = the target organization being pentested (what the Angular Assets page calls a "company"),
scoped to one Organization (the SaaS tenant). An Organization defines one or more Companies and their
scope rules - only assets/hosts matching that scope are ever in play for a task (see app/engine/guard.py).
"""
from sqlalchemy import JSON, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.mixins import IdMixin, OrgScopedMixin, TimestampMixin


class Company(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "companies"

    name: Mapped[str] = mapped_column(String(160), nullable=False)

    assets: Mapped[list["Asset"]] = relationship(back_populates="company", cascade="all, delete-orphan")
    scope_rules: Mapped[list["ScopeRule"]] = relationship(back_populates="company", cascade="all, delete-orphan")

    @property
    def asset_count(self) -> int:
        return len(self.assets)

    @property
    def scope(self) -> list[str]:
        return [rule.value for rule in self.scope_rules]


class ScopeRule(IdMixin, TimestampMixin, Base):
    """One allowed target for a company: a root domain, a CIDR/IP, or an explicit value. Everything the
    engine touches (recon, tool execution, traffic) is checked against these before it runs - this is the
    actual tenant-safety boundary, not just a UI label."""

    __tablename__ = "scope_rules"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # domain | ip | cidr | url
    value: Mapped[str] = mapped_column(String(255), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(255), nullable=True)

    company: Mapped["Company"] = relationship(back_populates="scope_rules")


class Asset(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """A discovered root_domain/ip/subdomain/service/endpoint - matches the Angular AssetRecord model
    1:1 (kind/value/tested/discoveredAt/port/service)."""

    __tablename__ = "assets"

    company_id: Mapped[str] = mapped_column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # root_domain | ip | subdomain | service | endpoint
    value: Mapped[str] = mapped_column(String(500), nullable=False)
    tested: Mapped[bool] = mapped_column(default=False, nullable=False)
    port: Mapped[int | None] = mapped_column(Integer, nullable=True)
    service: Mapped[str | None] = mapped_column(String(80), nullable=True)
    extra: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    company: Mapped["Company"] = relationship(back_populates="assets")

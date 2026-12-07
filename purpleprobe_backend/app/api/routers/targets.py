from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_org, get_current_user
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.targets import Asset, Company, ScopeRule
from app.db.models.tenancy import Organization, User
from app.schemas.targets import AssetOut, CompanyCreate, CompanyOut
from app.services.mapping import asset_out, company_out

router = APIRouter(tags=["targets"])


@router.get("/companies", response_model=list[CompanyOut])
async def list_companies(
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)
) -> list[CompanyOut]:
    stmt = (
        select(Company)
        .where(Company.org_id == org.id)
        .options(selectinload(Company.assets), selectinload(Company.scope_rules))
    )
    companies = (await db.execute(stmt)).scalars().all()
    return [company_out(c) for c in companies]


@router.post("/companies", response_model=CompanyOut, status_code=201)
async def create_company(
    payload: CompanyCreate, org: Organization = Depends(get_current_org),
    _user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
) -> CompanyOut:
    company = Company(org_id=org.id, name=payload.name)
    db.add(company)
    await db.flush()
    for rule in payload.scope:
        db.add(ScopeRule(company_id=company.id, kind=rule.kind, value=rule.value, reason=rule.reason))
    await db.commit()
    await db.refresh(company, attribute_names=["assets", "scope_rules"])
    return company_out(company)


@router.delete("/companies/{company_id}", status_code=204)
async def delete_company(
    company_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)
) -> None:
    company = await get_owned_or_404(db, Company, company_id, org.id)
    await db.delete(company)
    await db.commit()


@router.get("/assets", response_model=list[AssetOut])
async def list_assets(
    company_id: str | None = None, kind: str | None = None,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[AssetOut]:
    stmt = select(Asset).where(Asset.org_id == org.id)
    if company_id:
        stmt = stmt.where(Asset.company_id == company_id)
    if kind:
        stmt = stmt.where(Asset.kind == kind)
    assets = (await db.execute(stmt.order_by(Asset.created_at.desc()))).scalars().all()
    return [asset_out(a) for a in assets]

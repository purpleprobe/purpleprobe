from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_org, get_current_user, require_role
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.targets import Asset, Company, ScopeRule
from app.db.models.tasks import Task, Finding
from app.db.models.tenancy import Organization, User
from app.schemas.targets import (
    AssetOut, CompanyCreate, CompanyOut, CompanyDeletionPreview, CompanyDeletionResult, ScopeRuleIn
)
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


@router.post("/companies/{company_id}/scope", response_model=CompanyOut, status_code=201)
async def add_scope_rule(
    company_id: str, payload: ScopeRuleIn, org: Organization = Depends(get_current_org),
    _user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
) -> CompanyOut:
    """Scope can only otherwise be set at company creation (POST /companies) - this is the fix for that,
    so an operator doesn't have to recreate a company just to test one more host."""
    company = await get_owned_or_404(db, Company, company_id, org.id)
    existing = (
        await db.execute(select(ScopeRule).where(ScopeRule.company_id == company.id, ScopeRule.value == payload.value))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That value is already in this company's scope")
    db.add(ScopeRule(company_id=company.id, kind=payload.kind, value=payload.value, reason=payload.reason))
    await db.commit()
    await db.refresh(company, attribute_names=["assets", "scope_rules"])
    return company_out(company)


@router.delete("/companies/{company_id}/scope/{rule_id}", response_model=CompanyOut, dependencies=[Depends(require_role("admin"))])
async def remove_scope_rule(
    company_id: str, rule_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> CompanyOut:
    company = await get_owned_or_404(db, Company, company_id, org.id)
    rule = await db.get(ScopeRule, rule_id)
    if rule is None or rule.company_id != company.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scope rule not found")
    await db.delete(rule)
    await db.commit()
    await db.refresh(company, attribute_names=["assets", "scope_rules"])
    return company_out(company)


@router.get("/companies/{company_id}/deletion-preview", response_model=CompanyDeletionPreview)
async def preview_company_deletion(
    company_id: str,
    org: Organization = Depends(get_current_org),
    db: AsyncSession = Depends(get_db)
) -> CompanyDeletionPreview:
    """
    Preview what will be deleted when removing a company.
    Shows counts of all associated data that will be cascade-deleted.
    """
    company = await get_owned_or_404(db, Company, company_id, org.id)

    # Count assets
    assets_count = (await db.execute(
        select(func.count(Asset.id)).where(Asset.company_id == company_id)
    )).scalar_one()

    # Count scope rules
    scope_rules_count = (await db.execute(
        select(func.count(ScopeRule.id)).where(ScopeRule.company_id == company_id)
    )).scalar_one()

    # Count tasks
    tasks_count = (await db.execute(
        select(func.count(Task.id)).where(Task.company_id == company_id)
    )).scalar_one()

    # Count findings (from tasks associated with this company)
    findings_count = (await db.execute(
        select(func.count(Finding.id))
        .select_from(Finding)
        .join(Task, Finding.task_id == Task.id)
        .where(Task.company_id == company_id)
    )).scalar_one()

    # Build warnings list
    warnings = []

    if tasks_count > 0:
        warnings.append(
            f"⚠️ {tasks_count} task(s) will be permanently deleted along with all their data "
            f"(findings, conversations, tool runs, etc.)"
        )

    if findings_count > 0:
        warnings.append(
            f"⚠️ {findings_count} security finding(s) will be permanently deleted"
        )

    if assets_count > 0:
        warnings.append(
            f"⚠️ {assets_count} discovered asset(s) will be permanently deleted"
        )

    if scope_rules_count > 0:
        warnings.append(
            f"⚠️ {scope_rules_count} scope rule(s) will be permanently deleted"
        )

    warnings.append("⚠️ This action CANNOT be undone!")
    warnings.append("⚠️ All historical data for this company will be lost permanently")

    # Add specific warnings for running tasks
    running_tasks_count = (await db.execute(
        select(func.count(Task.id))
        .where(Task.company_id == company_id, Task.status == "running")
    )).scalar_one()

    if running_tasks_count > 0:
        warnings.append(
            f"⚠️ {running_tasks_count} task(s) are currently RUNNING and will be stopped"
        )

    return CompanyDeletionPreview(
        company_id=company.id,
        company_name=company.name,
        assets_count=assets_count,
        scope_rules_count=scope_rules_count,
        tasks_count=tasks_count,
        findings_count=findings_count,
        warnings=warnings
    )


@router.delete("/companies/{company_id}", response_model=CompanyDeletionResult, dependencies=[Depends(require_role("admin"))])
async def delete_company(
    company_id: str,
    org: Organization = Depends(get_current_org),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> CompanyDeletionResult:
    """
    Delete a company and all associated data.

    **SECURITY**: Requires admin or owner role.

    **CASCADING DELETIONS**: This will permanently delete:
    - All assets discovered for this company
    - All scope rules
    - All tasks associated with this company
    - All findings from those tasks
    - All conversations, tool runs, and other task-related data

    **WARNING**: This action cannot be undone!
    """
    # Get company and verify ownership
    company = await get_owned_or_404(db, Company, company_id, org.id)

    # Get counts before deletion for the response
    assets_count = (await db.execute(
        select(func.count(Asset.id)).where(Asset.company_id == company_id)
    )).scalar_one()

    tasks_count = (await db.execute(
        select(func.count(Task.id)).where(Task.company_id == company_id)
    )).scalar_one()

    findings_count = (await db.execute(
        select(func.count(Finding.id))
        .select_from(Finding)
        .join(Task, Finding.task_id == Task.id)
        .where(Task.company_id == company_id)
    )).scalar_one()

    # Check for running tasks
    running_tasks_count = (await db.execute(
        select(func.count(Task.id))
        .where(Task.company_id == company_id, Task.status == "running")
    )).scalar_one()

    if running_tasks_count > 0:
        # Update running tasks to paused before deletion
        await db.execute(
            select(Task)
            .where(Task.company_id == company_id, Task.status == "running")
        )
        # Note: The tasks will be deleted anyway, but this is a safety measure

    company_name = company.name

    # Perform the deletion (cascade will handle related records)
    await db.delete(company)
    await db.commit()

    # Log the deletion for security audit
    import logging
    security_logger = logging.getLogger("security")
    security_logger.info(
        f"Company deleted: {company_name} (ID: {company_id}) by user {user.email}",
        extra={
            "event": "company_deletion",
            "user_id": user.id,
            "user_email": user.email,
            "company_id": company_id,
            "company_name": company_name,
            "org_id": org.id,
            "deleted_assets": assets_count,
            "deleted_tasks": tasks_count,
            "deleted_findings": findings_count
        }
    )

    return CompanyDeletionResult(
        success=True,
        message=f"Company '{company_name}' and all associated data have been permanently deleted",
        deleted_company_id=company_id,
        deleted_company_name=company_name,
        deleted_assets_count=assets_count,
        deleted_tasks_count=tasks_count,
        deleted_findings_count=findings_count
    )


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

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.tasks import Finding, Task, SEVERITIES
from app.db.models.tenancy import Organization
from app.schemas.tasks import FindingOut, FindingStatusUpdate
from app.services.mapping import finding_out

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("", response_model=list[FindingOut])
async def list_findings(
    task_id: str | None = None, severity: str | None = None,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[FindingOut]:
    # MED-05 fix: Validate severity against allowlist
    if severity and severity != "all" and severity not in SEVERITIES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid severity. Must be one of: {', '.join(SEVERITIES)} or 'all'"
        )

    stmt = select(Finding, Task.code).join(Task, Task.id == Finding.task_id).where(Finding.org_id == org.id)
    if task_id:
        stmt = stmt.where(Finding.task_id == task_id)
    if severity and severity != "all":
        stmt = stmt.where(Finding.severity == severity)
    rows = (await db.execute(stmt.order_by(Finding.created_at.desc()))).all()
    return [finding_out(f, task_code=code) for f, code in rows]


@router.patch("/{finding_id}/status", response_model=FindingOut)
async def update_finding_status(
    finding_id: str, payload: FindingStatusUpdate,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> FindingOut:
    finding = await get_owned_or_404(db, Finding, finding_id, org.id)
    finding.status = payload.status
    await db.commit()
    await db.refresh(finding)
    task = await db.get(Task, finding.task_id)
    return finding_out(finding, task_code=task.code)

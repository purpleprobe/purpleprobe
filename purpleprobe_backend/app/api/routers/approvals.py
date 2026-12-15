from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.guardrails import Approval
from app.db.models.tasks import Task
from app.db.models.tenancy import Organization
from app.engine.orchestrator import enqueue_task_tick
from app.schemas.guardrails import ApprovalDecision, ApprovalOut
from app.services.mapping import approval_out

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("", response_model=list[ApprovalOut])
async def list_approvals(
    task_id: str | None = None, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[ApprovalOut]:
    stmt = select(Approval, Task.code).join(Task, Task.id == Approval.task_id).where(Approval.org_id == org.id)
    if task_id:
        stmt = stmt.where(Approval.task_id == task_id)
    rows = (await db.execute(stmt.order_by(Approval.created_at.desc()))).all()
    return [approval_out(a, task_code=code) for a, code in rows]


@router.post("/{approval_id}/decide", response_model=ApprovalOut)
async def decide_approval(
    approval_id: str, payload: ApprovalDecision, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> ApprovalOut:
    approval = await get_owned_or_404(db, Approval, approval_id, org.id)
    approval.status = "approved" if payload.approve else "denied"
    task = await db.get(Task, approval.task_id)
    resume = task is not None and task.status == "paused"
    if resume:
        task.status = "running"
    await db.commit()
    await db.refresh(approval)
    if resume:
        await enqueue_task_tick(task.id, task.org_id)
    return approval_out(approval, task_code=task.code)

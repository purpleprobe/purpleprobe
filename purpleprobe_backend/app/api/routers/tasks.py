from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, get_current_user
from app.core.slug import task_code as make_task_code
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.agents import LlmProfile
from app.db.models.tasks import Finding, Task
from app.db.models.tenancy import Organization, User
from app.engine.orchestrator import enqueue_task_tick
from app.schemas.tasks import TaskCreate, TaskOut, TaskStatusUpdate
from app.services.mapping import severity_counts_for, task_out

router = APIRouter(prefix="/tasks", tags=["tasks"])


async def _llm_profile_name(db: AsyncSession, profile_id: str | None) -> str | None:
    if not profile_id:
        return None
    profile = await db.get(LlmProfile, profile_id)
    return profile.name if profile else None


async def _task_response(db: AsyncSession, task: Task) -> TaskOut:
    findings = (await db.execute(select(Finding).where(Finding.task_id == task.id))).scalars().all()
    return task_out(
        task,
        llm_profile_name=await _llm_profile_name(db, task.llm_profile_id),
        severity_counts=severity_counts_for(findings),
    )


@router.get("", response_model=list[TaskOut])
async def list_tasks(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[TaskOut]:
    tasks = (await db.execute(select(Task).where(Task.org_id == org.id).order_by(Task.updated_at.desc()))).scalars().all()
    return [await _task_response(db, t) for t in tasks]


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> TaskOut:
    task = await get_owned_or_404(db, Task, task_id, org.id)
    return await _task_response(db, task)


@router.post("", response_model=TaskOut, status_code=201)
async def create_task(
    payload: TaskCreate, org: Organization = Depends(get_current_org),
    _user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = Task(
        org_id=org.id, code=make_task_code(payload.title), title=payload.title,
        company_id=payload.company_id, target=payload.target, goal=payload.goal,
        llm_profile_id=payload.llm_profile_id, status="queued", progress_done=0, progress_total=4,
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)
    await enqueue_task_tick(task.id, task.org_id)
    return await _task_response(db, task)


@router.patch("/{task_id}/status", response_model=TaskOut)
async def update_task_status(
    task_id: str, payload: TaskStatusUpdate, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = await get_owned_or_404(db, Task, task_id, org.id)
    task.status = payload.status
    await db.commit()
    await db.refresh(task)
    if task.status == "running":
        await enqueue_task_tick(task.id, task.org_id)
    return await _task_response(db, task)

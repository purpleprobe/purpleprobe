from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, get_current_user
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.tasks import TaskSchedule
from app.db.models.tenancy import Organization, User
from app.engine.scheduler import compute_next_run
from app.schemas.tasks import TaskScheduleIn, TaskScheduleOut, TaskScheduleUpdate
from app.services.mapping import task_schedule_out

router = APIRouter(prefix="/schedules", tags=["schedules"])


@router.get("", response_model=list[TaskScheduleOut])
async def list_schedules(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[TaskScheduleOut]:
    rows = (await db.execute(select(TaskSchedule).where(TaskSchedule.org_id == org.id).order_by(TaskSchedule.created_at.desc()))).scalars().all()
    return [task_schedule_out(s) for s in rows]


@router.post("", response_model=TaskScheduleOut, status_code=201)
async def create_schedule(
    payload: TaskScheduleIn, org: Organization = Depends(get_current_org),
    _user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
) -> TaskScheduleOut:
    sched = TaskSchedule(
        org_id=org.id, company_id=payload.company_id, title=payload.title, target=payload.target,
        goal=payload.goal, llm_profile_id=payload.llm_profile_id, kind=payload.kind,
        interval_minutes=payload.interval_minutes, weekday=payload.weekday, time_of_day=payload.time_of_day,
        enabled=True, next_run_at=datetime.now(timezone.utc),
    )
    sched.next_run_at = compute_next_run(sched)
    db.add(sched)
    await db.commit()
    await db.refresh(sched)
    return task_schedule_out(sched)


@router.patch("/{schedule_id}", response_model=TaskScheduleOut)
async def update_schedule(
    schedule_id: str, payload: TaskScheduleUpdate, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> TaskScheduleOut:
    sched = await get_owned_or_404(db, TaskSchedule, schedule_id, org.id)
    if payload.enabled is not None:
        sched.enabled = payload.enabled
    if payload.title is not None:
        sched.title = payload.title
    if payload.goal is not None:
        sched.goal = payload.goal
    reschedule = False
    if payload.interval_minutes is not None:
        sched.interval_minutes = payload.interval_minutes
        reschedule = True
    if payload.weekday is not None:
        sched.weekday = payload.weekday
        reschedule = True
    if payload.time_of_day is not None:
        sched.time_of_day = payload.time_of_day
        reschedule = True
    if reschedule:
        sched.next_run_at = compute_next_run(sched)
    await db.commit()
    await db.refresh(sched)
    return task_schedule_out(sched)


@router.delete("/{schedule_id}", status_code=204)
async def delete_schedule(schedule_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> None:
    sched = await get_owned_or_404(db, TaskSchedule, schedule_id, org.id)
    await db.delete(sched)
    await db.commit()

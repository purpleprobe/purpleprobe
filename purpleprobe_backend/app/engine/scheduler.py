"""Phase 5 recurring-mission poller: the in-process asyncio background loop app/main.py starts at
startup/shutdown, scoped down from ARTEX's 6 trigger types (scheduler.go) to the two time-based ones
(interval/calendar) - finding/goal/tool-call/task-create triggers are reactive to in-flight state, not a
good fit for a periodic poller.

Every POLL_INTERVAL_SECONDS it looks for enabled TaskSchedule rows whose next_run_at has passed, creates
a real new Task from each one (the exact same shape the "Launch mission" form submits via
app/api/routers/tasks.py create_task) and enqueues it the normal way, then advances next_run_at:
- "interval" schedules fire every interval_minutes from the moment they just fired.
- "calendar" schedules fire at time_of_day (UTC, "HH:MM") on weekday (0=Monday..6=Sunday), or every day
  if weekday is None.

Pure in-process asyncio, like the orchestrator's own task tick - no new process or dependency, so this
also works without Redis/arq running locally (see Settings.use_background_queue).
"""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.slug import task_code as make_task_code
from app.db.base import AsyncSessionLocal
from app.db.models.tasks import Task, TaskSchedule
from app.engine.orchestrator import MAX_ACTIONS, enqueue_task_tick

logger = logging.getLogger(__name__)

POLL_INTERVAL_SECONDS = 60


def compute_next_run(sched: TaskSchedule, *, after: datetime | None = None) -> datetime:
    """The next UTC instant this schedule should fire, strictly after `after` (default: now)."""
    now = after or datetime.now(timezone.utc)
    if sched.kind == "interval":
        return now + timedelta(minutes=sched.interval_minutes or 60)

    hour, minute = (int(p) for p in (sched.time_of_day or "00:00").split(":"))
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    if sched.weekday is not None:
        while candidate.weekday() != sched.weekday:
            candidate += timedelta(days=1)
    return candidate


async def _fire(db, sched: TaskSchedule) -> None:
    task = Task(
        org_id=sched.org_id, code=make_task_code(sched.title), title=sched.title,
        company_id=sched.company_id, target=sched.target, goal=sched.goal,
        llm_profile_id=sched.llm_profile_id, status="queued", progress_done=0, progress_total=MAX_ACTIONS,
    )
    db.add(task)
    sched.last_run_at = datetime.now(timezone.utc)
    sched.run_count += 1
    sched.next_run_at = compute_next_run(sched, after=sched.last_run_at)
    await db.commit()
    await db.refresh(task)
    logger.info("schedule %s (%s): fired, created task %s", sched.id, sched.title, task.code)
    await enqueue_task_tick(task.id, task.org_id)


async def _tick() -> None:
    async with AsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)
        due = (
            await db.execute(select(TaskSchedule).where(TaskSchedule.enabled.is_(True), TaskSchedule.next_run_at <= now))
        ).scalars().all()
        for sched in due:
            try:
                await _fire(db, sched)
            except Exception:
                logger.exception("schedule %s: failed to fire", sched.id)
                await db.rollback()


async def run_scheduler_loop() -> None:
    """Runs until cancelled - app/main.py's lifespan starts this once at startup and cancels it at
    shutdown. A crashed tick is logged and swallowed so one bad schedule can't kill the whole poller."""
    while True:
        try:
            await _tick()
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("scheduler tick crashed")
        await asyncio.sleep(POLL_INTERVAL_SECONDS)

"""Background worker process: `arq app.workers.arq_worker.WorkerSettings`. Only needed in production
(Redis configured) - in local dev without Redis, app/engine/orchestrator.py falls back to running ticks
in-process instead, so you don't have to run this to try the API out.
"""
from arq.connections import RedisSettings

from app.core.config import get_settings
from app.engine.orchestrator import run_task_tick as _run_task_tick_impl

settings = get_settings()


async def run_task_tick(_ctx, task_id: str, org_id: str) -> None:
    """Registered under this exact name because app/engine/orchestrator.py's enqueue_task_tick()
    enqueues the job as "run_task_tick" - keep the two in sync if either is renamed."""
    await _run_task_tick_impl(task_id, org_id)


class WorkerSettings:
    functions = [run_task_tick]
    redis_settings = RedisSettings.from_dsn(settings.redis_url)

    @staticmethod
    async def on_startup(ctx):  # noqa: ANN001
        ctx["app"] = "purpleprobe-worker"

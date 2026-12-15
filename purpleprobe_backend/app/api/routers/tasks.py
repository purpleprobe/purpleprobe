from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.api.deps import get_current_org, get_current_user, require_role
from app.core.slug import task_code as make_task_code
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.agents import LlmProfile, ToolRun
from app.db.models.chat import Conversation, Message
from app.db.models.tasks import DiscoverItem, Finding, Goal, Task
from app.db.models.tenancy import Organization, User
from app.engine.orchestrator import MAX_ACTIONS, enqueue_task_tick
from app.schemas.tasks import GoalOut, ReportOut, TaskCreate, TaskDeletionPreview, TaskDeletionResult, TaskOut, TaskStatusUpdate
from app.services.mapping import goal_out, report_out, severity_counts_for, task_out
from app.services.reports import task_report_markdown

router = APIRouter(prefix="/tasks", tags=["tasks"])
security_logger = logging.getLogger("security")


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


@router.get("/{task_id}/goals", response_model=list[GoalOut])
async def list_task_goals(task_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[GoalOut]:
    """Empty when the task had no LLM profile at start (app/engine/orchestrator.py _decompose_goals) -
    the task still runs fine, it just has no sub-goal checklist, only the action budget."""
    await get_owned_or_404(db, Task, task_id, org.id)
    rows = (await db.execute(select(Goal).where(Goal.task_id == task_id).order_by(Goal.order))).scalars().all()
    return [goal_out(g) for g in rows]


@router.get("/{task_id}/report", response_model=ReportOut)
async def get_task_report(task_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> ReportOut:
    """Backs the task detail page's Report tab export - a deterministic Markdown document, not an
    LLM-authored one (see app/services/reports.py)."""
    task = await get_owned_or_404(db, Task, task_id, org.id)
    findings = (await db.execute(select(Finding).where(Finding.task_id == task_id))).scalars().all()
    goals = (await db.execute(select(Goal).where(Goal.task_id == task_id).order_by(Goal.order))).scalars().all()
    items = (await db.execute(select(DiscoverItem).where(DiscoverItem.task_id == task_id))).scalars().all()
    return report_out(task_report_markdown(task, findings=findings, goals=goals, discover_items=items))


@router.post("", response_model=TaskOut, status_code=201)
async def create_task(
    payload: TaskCreate, org: Organization = Depends(get_current_org),
    _user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db),
) -> TaskOut:
    task = Task(
        org_id=org.id, code=make_task_code(payload.title), title=payload.title,
        company_id=payload.company_id, target=payload.target, goal=payload.goal,
        llm_profile_id=payload.llm_profile_id, status="queued", progress_done=0, progress_total=MAX_ACTIONS,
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


@router.get("/{task_id}/deletion-preview", response_model=TaskDeletionPreview)
async def preview_task_deletion(
    task_id: str,
    org: Organization = Depends(get_current_org),
    db: AsyncSession = Depends(get_db)
) -> TaskDeletionPreview:
    """
    Preview what will be deleted when removing a task.
    Shows counts of all associated data that will be cascade-deleted.
    """
    task = await get_owned_or_404(db, Task, task_id, org.id)

    # Count findings
    findings_count = (await db.execute(
        select(func.count(Finding.id)).where(Finding.task_id == task_id)
    )).scalar_one()

    # Count conversations
    conversations_count = (await db.execute(
        select(func.count(Conversation.id)).where(Conversation.task_id == task_id)
    )).scalar_one()

    # Count messages (for info)
    messages_count = (await db.execute(
        select(func.count(Message.id))
        .select_from(Message)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(Conversation.task_id == task_id)
    )).scalar_one()

    # Count tool runs
    tool_runs_count = (await db.execute(
        select(func.count(ToolRun.id)).where(ToolRun.task_id == task_id)
    )).scalar_one()

    # Count discover items
    discover_items_count = (await db.execute(
        select(func.count(DiscoverItem.id)).where(DiscoverItem.task_id == task_id)
    )).scalar_one()

    # Build warnings list
    warnings = []

    if findings_count > 0:
        warnings.append(
            f"⚠️ {findings_count} security finding(s) will be permanently deleted"
        )

    if conversations_count > 0:
        warnings.append(
            f"⚠️ {conversations_count} conversation(s) with {messages_count} message(s) will be permanently deleted"
        )

    if tool_runs_count > 0:
        warnings.append(
            f"⚠️ {tool_runs_count} tool execution record(s) will be permanently deleted"
        )

    if discover_items_count > 0:
        warnings.append(
            f"⚠️ {discover_items_count} discovery record(s) will be permanently deleted"
        )

    warnings.append("⚠️ This action CANNOT be undone!")
    warnings.append("⚠️ All historical data for this task will be lost permanently")

    # Warn if task is running
    if task.status == "running":
        warnings.append("⚠️ This task is currently RUNNING and will be stopped")

    return TaskDeletionPreview(
        task_id=task.id,
        task_code=task.code,
        task_title=task.title,
        findings_count=findings_count,
        conversations_count=conversations_count,
        tool_runs_count=tool_runs_count,
        discover_items_count=discover_items_count,
        warnings=warnings
    )


@router.delete("/{task_id}", response_model=TaskDeletionResult, dependencies=[Depends(require_role("admin"))])
async def delete_task(
    task_id: str,
    org: Organization = Depends(get_current_org),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> TaskDeletionResult:
    """
    Delete a task and all associated data.

    **SECURITY**: Requires admin or owner role.

    **CASCADING DELETIONS**: This will permanently delete:
    - All findings for this task
    - All conversations and messages
    - All tool execution records
    - All discovery items
    - All related data

    **WARNING**: This action cannot be undone!
    """
    # Get task and verify ownership
    task = await get_owned_or_404(db, Task, task_id, org.id)

    # Get counts before deletion for the response
    findings_count = (await db.execute(
        select(func.count(Finding.id)).where(Finding.task_id == task_id)
    )).scalar_one()

    task_code = task.code
    task_title = task.title

    # Perform the deletion (cascade will handle related records)
    await db.delete(task)
    await db.commit()

    # Log the deletion for security audit
    security_logger.info(
        f"Task deleted: {task_code} - {task_title} by user {user.email}",
        extra={
            "event": "task_deletion",
            "user_id": user.id,
            "user_email": user.email,
            "task_id": task_id,
            "task_code": task_code,
            "task_title": task_title,
            "org_id": org.id,
            "deleted_findings": findings_count
        }
    )

    return TaskDeletionResult(
        success=True,
        message=f"Task '{task_code}' and all associated data have been permanently deleted",
        deleted_task_id=task_id,
        deleted_task_code=task_code,
        deleted_findings_count=findings_count
    )

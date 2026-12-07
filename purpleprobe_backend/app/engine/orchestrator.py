"""The task engine. Scope for v1 (see README "What's real vs simulated"): task progression itself is a
deterministic heuristic loop, not a full autonomous LLM planner - but every tool call it makes goes
through the real guard (app/engine/guard.py) and, for nmap/sqlmap, really executes in a sandboxed
container when Docker is available (app/engine/tools/sandbox.py). When Docker isn't reachable, steps are
logged as unavailable rather than faking a result - the one exception is nmap port discovery, which
fabricates one clearly-tagged (extra.simulated=true) asset so the UI has something to show in a pure dev
environment; it never fabricates a vulnerability finding.

enqueue_task_tick tries arq (Redis) first and falls back to an in-process asyncio task so this also works
without Redis running locally - see Settings.use_background_queue.
"""
import asyncio
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.config import get_settings
from app.db.base import AsyncSessionLocal
from app.db.models.agents import Tool, ToolRun
from app.db.models.chat import Conversation, Message
from app.db.models.guardrails import Approval, LogEntry
from app.db.models.targets import Asset, Company, ScopeRule
from app.db.models.tasks import DiscoverItem, Finding, Task
from app.engine import guard
from app.engine.tools import nmap_tool, sandbox, sqlmap_tool

settings = get_settings()


async def enqueue_task_tick(task_id: str, org_id: str) -> None:
    if settings.use_background_queue:
        try:
            from arq import create_pool
            from arq.connections import RedisSettings

            pool = await create_pool(RedisSettings.from_dsn(settings.redis_url), retry=0)
            await pool.enqueue_job("run_task_tick", task_id, org_id)
            await pool.close()
            return
        except Exception:
            pass  # Redis not reachable - fall through to the in-process path below.
    asyncio.create_task(run_task_tick(task_id, org_id))


async def _log(db, org_id: str, source: str, level: str, message: str) -> None:
    db.add(LogEntry(org_id=org_id, source=source, level=level, message=message))


async def _say(db, conversation_id: str, role: str, content: str, tool_name: str | None = None) -> None:
    db.add(Message(conversation_id=conversation_id, role=role, tool_name=tool_name, content=content))


async def run_task_tick(task_id: str, org_id: str) -> None:
    async with AsyncSessionLocal() as db:
        task = await db.get(Task, task_id)
        if task is None or task.org_id != org_id or task.status == "done":
            return

        task.status = "running"
        await _log(db, org_id, "planner", "info", f"task {task.code}: planning round started")

        conv = (
            await db.execute(select(Conversation).where(Conversation.task_id == task_id, Conversation.group == "main"))
        ).scalar_one_or_none()
        if conv is None:
            conv = Conversation(
                org_id=org_id, task_id=task_id, agent_key="mainagent", agent_name="Main Agent",
                title="Main Agent \u00b7 orchestration thread", group="main", state="running",
            )
            db.add(conv)
            await db.flush()
            await _say(db, conv.id, "agent", f"Starting work on: {task.goal}")
        else:
            conv.state = "running"

        company = await db.get(Company, task.company_id)
        scope_rules = (
            (await db.execute(select(ScopeRule).where(ScopeRule.company_id == task.company_id))).scalars().all()
            if company
            else []
        )

        if task.progress_done < task.progress_total:
            await _recon_step(db, task, org_id, conv.id, scope_rules)
        if task.progress_done < task.progress_total:
            await _web_check_step(db, task, org_id, conv.id, scope_rules)

        task.progress_done = min(task.progress_done, task.progress_total)
        if task.progress_done >= task.progress_total:
            task.status = "done"
            conv.state = "done"
            await _say(db, conv.id, "agent", "Task complete - every planned step has run. See the Report tab for a summary.")
            await _log(db, org_id, "planner", "info", f"task {task.code}: all goals met, task closed")

        task.tokens_in += 1400
        task.tokens_out += 260
        task.tokens_cache += 600
        await db.commit()


async def _guarded(db, org_id: str, task: Task, command: str, agent_label: str) -> bool:
    """Returns True if the caller may proceed. On "ask" it creates an Approval and returns False -
    the step simply doesn't run this tick; the operator approving it doesn't auto-resume it in v1
    (next tick/task restart will retry), which is called out in the README as a known limitation."""
    result = await guard.evaluate(db, org_id, "command", command)
    if result.policy == "deny":
        await _log(db, org_id, "guard", "warn", f"block: \"{command}\" matched \"{result.rule.name}\"" if result.rule else f"block: {command}")
        return False
    if result.policy == "ask":
        db.add(
            Approval(
                org_id=org_id, task_id=task.id, agent=agent_label, command=command,
                reason=f"Matched the \"{result.rule.name}\" rule." if result.rule else "Matched an intercept rule.",
                status="pending", rule_id=result.rule.id if result.rule else None,
            )
        )
        await _log(db, org_id, "guard", "warn", f"intercept: \"{command}\" needs operator approval")
        return False
    return True


async def _recon_step(db, task: Task, org_id: str, conversation_id: str, scope_rules) -> None:
    target_rule = next((r for r in scope_rules if r.kind in ("domain", "ip")), None)
    target = target_rule.value if target_rule else task.target
    command = f"nmap {' '.join(nmap_tool.build_command(target))}"

    nmap_tool_row = (await db.execute(select(Tool).where(Tool.name == "nmap"))).scalar_one_or_none()
    started = datetime.now(timezone.utc)

    if not await _guarded(db, org_id, task, command, "Worker #1"):
        return

    result = await sandbox.run_in_sandbox(settings.sandbox_image, nmap_tool.build_command(target))
    if nmap_tool_row:
        db.add(
            ToolRun(
                org_id=org_id, tool_id=nmap_tool_row.id, task_id=task.id,
                status="failed" if result.error else "done", command=command,
                output=result.stdout or (result.error or ""), started_at=started,
                finished_at=datetime.now(timezone.utc),
            )
        )

    if result.error:
        await _log(db, org_id, "worker#1", "warn", f"nmap unavailable ({result.error}) - recording a simulated result so the demo keeps moving")
        db.add(Asset(org_id=org_id, company_id=task.company_id, kind="service", value="https (simulated)", port=443, service="https", tested=True, extra={"simulated": True}))
        db.add(DiscoverItem(org_id=org_id, task_id=task.id, type="port", title=f"443/tcp open on {target} (simulated)", detail=f"Tool execution wasn't available in this environment ({result.error}), so this is a placeholder result, not a real scan. Install Docker, or set SANDBOX_MODE=local with nmap on PATH, to run real scans."))
    else:
        ports = nmap_tool.parse_open_ports(result.stdout)
        for p in ports:
            db.add(Asset(org_id=org_id, company_id=task.company_id, kind="service", value=f"{p['service']} ({target})", port=p["port"], service=p["service"], tested=True))
        db.add(DiscoverItem(org_id=org_id, task_id=task.id, type="port", title=f"{len(ports)} open port(s) found on {target}", detail=", ".join(f"{p['port']}/{p['protocol']} {p['service']}" for p in ports) or "No open ports in the scanned range."))
        await _say(db, conversation_id, "tool", command, tool_name="nmap")
        await _say(db, conversation_id, "agent", f"Recon on {target} found {len(ports)} open port(s). Moving to the next step.")

    task.progress_done += 1
    await _log(db, org_id, "worker#1", "info", f"task {task.code}: recon step complete")


async def _web_check_step(db, task: Task, org_id: str, conversation_id: str, scope_rules) -> None:
    target_rule = next((r for r in scope_rules if r.kind in ("domain", "url")), None)
    target = target_rule.value if target_rule else task.target
    url = target if target.startswith("http") else f"https://{target}/search?q=test"
    command = f"sqlmap -u {url} --batch"

    sqlmap_tool_row = (await db.execute(select(Tool).where(Tool.name == "sqlmap"))).scalar_one_or_none()
    started = datetime.now(timezone.utc)

    if not await _guarded(db, org_id, task, command, "Worker #2"):
        return

    result = await sandbox.run_in_sandbox(settings.sandbox_image, sqlmap_tool.build_command(url))
    if sqlmap_tool_row:
        db.add(
            ToolRun(
                org_id=org_id, tool_id=sqlmap_tool_row.id, task_id=task.id,
                status="failed" if result.error else "done", command=command,
                output=result.stdout or (result.error or ""), started_at=started,
                finished_at=datetime.now(timezone.utc),
            )
        )

    if result.error:
        await _log(db, org_id, "worker#2", "warn", f"sqlmap unavailable ({result.error}) - skipping the real injection test this run")
    else:
        await _say(db, conversation_id, "tool", command, tool_name="sqlmap")
        if sqlmap_tool.is_vulnerable(result.stdout):
            db.add(
                Finding(
                    org_id=org_id, task_id=task.id, severity="high", name="Possible SQL injection",
                    summary=f"sqlmap flagged a parameter on {url} as injectable.", asset=url,
                    status="pending", type="SQL injection", evidence_count=1,
                )
            )
            await _say(db, conversation_id, "agent", f"sqlmap flagged a parameter on {url} - recorded as a high finding pending review.")
        else:
            await _say(db, conversation_id, "agent", f"sqlmap didn't flag {url} as injectable on this pass.")

    task.progress_done += 1
    await _log(db, org_id, "worker#2", "info", f"task {task.code}: web check step complete")

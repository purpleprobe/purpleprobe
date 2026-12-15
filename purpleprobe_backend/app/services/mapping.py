"""Explicit ORM -> API schema mapping. Kept separate from `from_attributes` auto-mapping because several
fields need real computation (Task.severityCounts from its findings, Company.scope/assetCount from its
scope rules/assets, LlmProfile.keyMasked instead of ever serialising the real key) or a renamed source
column (created_at -> discoveredAt/time) - better to make that explicit here once than risk a route
quietly leaking a stored secret or silently returning a stale computed value.
"""
from collections import Counter

from app.core.crypto import decrypt_secret, mask_secret
from app.db.models.agents import Agent, LlmProfile, McpServer, McpTool, Skill, Tool
from app.db.models.chat import Conversation, Message
from app.db.models.guardrails import Approval, InterceptRule, LogEntry
from app.db.models.targets import Asset, Company
from app.db.models.tasks import DiscoverItem, Finding, FindingCase, FindingRetest, Goal, Task, TaskSchedule
from app.db.models.traffic import TrafficEntry
from app.schemas.agents import AgentOut, LlmProfileOut, McpServerOut, McpToolOut, SkillOut, ToolOut
from app.schemas.chat import ChatConversationOut, ChatMessageOut
from app.schemas.guardrails import ApprovalOut, InterceptRuleOut, LogEntryOut
from app.schemas.targets import AssetOut, CompanyOut, ScopeRuleOut
from app.schemas.tasks import (
    DiscoverItemOut, FindingCaseOut, FindingOut, FindingRetestOut, GoalOut, ReportOut, SeverityCounts,
    TaskOut, TaskProgress, TaskScheduleOut,
)
from app.schemas.traffic import TrafficEntryDetailOut, TrafficEntryOut


def company_out(company: Company) -> CompanyOut:
    rules = company.scope_rules if company.scope_rules is not None else []
    return CompanyOut(
        id=company.id,
        name=company.name,
        asset_count=len(company.assets) if company.assets is not None else 0,
        scope=[rule.value for rule in rules],
        scope_rules=[
            ScopeRuleOut(id=rule.id, kind=rule.kind, value=rule.value, reason=rule.reason) for rule in rules
        ],
    )


def asset_out(asset: Asset) -> AssetOut:
    return AssetOut(
        id=asset.id, kind=asset.kind, value=asset.value, company_id=asset.company_id,
        tested=asset.tested, discovered_at=asset.created_at, port=asset.port, service=asset.service,
    )


def task_out(task: Task, *, llm_profile_name: str | None, severity_counts: dict[str, int] | None = None) -> TaskOut:
    counts = severity_counts or {}
    return TaskOut(
        id=task.id, code=task.code, title=task.title, target=task.target, goal=task.goal,
        status=task.status,
        progress=TaskProgress(done=task.progress_done, total=task.progress_total),
        severity_counts=SeverityCounts(
            critical=counts.get("critical", 0), high=counts.get("high", 0),
            medium=counts.get("medium", 0), low=counts.get("low", 0),
        ),
        llm_profile=llm_profile_name,
        started_at=task.created_at, last_activity_at=task.updated_at, starred=task.starred,
        tokens_in=task.tokens_in, tokens_out=task.tokens_out, tokens_cache=task.tokens_cache,
    )


def severity_counts_for(findings: list[Finding]) -> dict[str, int]:
    return dict(Counter(f.severity for f in findings))


def finding_out(finding: Finding, *, task_code: str) -> FindingOut:
    return FindingOut(
        id=finding.id, task_id=finding.task_id, task_code=task_code, severity=finding.severity,
        name=finding.name, summary=finding.summary, asset=finding.asset, status=finding.status,
        type=finding.type, evidence_count=finding.evidence_count, time=finding.created_at,
        source_tool=finding.source_tool, case_id=finding.case_id,
    )


def goal_out(goal: Goal) -> GoalOut:
    return GoalOut(
        id=goal.id, task_id=goal.task_id, order=goal.order, text=goal.text,
        criterion=goal.criterion, status=goal.status, evidence=goal.evidence,
    )


def finding_retest_out(retest: FindingRetest) -> FindingRetestOut:
    return FindingRetestOut(
        id=retest.id, finding_id=retest.finding_id, verdict=retest.verdict,
        summary=retest.summary, evidence=retest.evidence, command=retest.command, time=retest.created_at,
    )


def finding_case_out(case: FindingCase, *, members: list[Finding] | None = None) -> FindingCaseOut:
    rows = members if members is not None else (case.members or [])
    return FindingCaseOut(
        id=case.id, title=case.title, summary=case.summary, status=case.status,
        member_count=len(rows),
        severity_counts=SeverityCounts(**{k: v for k, v in severity_counts_for(rows).items()}),
        created_at=case.created_at,
    )


def report_out(markdown: str) -> ReportOut:
    return ReportOut(markdown=markdown)


def discover_item_out(item: DiscoverItem) -> DiscoverItemOut:
    return DiscoverItemOut(
        id=item.id, task_id=item.task_id, type=item.type, title=item.title, detail=item.detail,
        time=item.created_at,
    )


def traffic_entry_out(entry: TrafficEntry) -> TrafficEntryOut:
    return TrafficEntryOut(
        id=entry.id, time=entry.created_at, host=entry.host, method=entry.method, url=entry.url,
        status=entry.status, content_type=entry.content_type, size_bytes=entry.size_bytes,
        flagged=entry.flagged, duration_ms=entry.duration_ms,
    )


def traffic_entry_detail_out(entry: TrafficEntry) -> TrafficEntryDetailOut:
    return TrafficEntryDetailOut(
        id=entry.id, time=entry.created_at, host=entry.host, method=entry.method, url=entry.url,
        status=entry.status, content_type=entry.content_type, size_bytes=entry.size_bytes,
        flagged=entry.flagged, duration_ms=entry.duration_ms,
        request_headers=entry.request_headers or {}, request_body=entry.request_body,
        request_body_truncated=entry.request_body_truncated,
        response_headers=entry.response_headers or {}, response_body=entry.response_body,
        response_body_truncated=entry.response_body_truncated,
    )


def intercept_rule_out(rule: InterceptRule) -> InterceptRuleOut:
    return InterceptRuleOut(
        id=rule.id, name=rule.name, target=rule.target, match_type=rule.match_type,
        pattern=rule.pattern, policy=rule.policy, priority=rule.priority, enabled=rule.enabled,
    )


def approval_out(approval: Approval, *, task_code: str) -> ApprovalOut:
    return ApprovalOut(
        id=approval.id, time=approval.created_at, agent=approval.agent, task_code=task_code,
        command=approval.command, reason=approval.reason, status=approval.status,
    )


def log_entry_out(entry: LogEntry) -> LogEntryOut:
    return LogEntryOut(id=entry.id, time=entry.created_at, source=entry.source, level=entry.level, message=entry.message)


def agent_out(agent: Agent) -> AgentOut:
    return AgentOut(
        id=agent.id, key=agent.key, name=agent.name, kind=agent.kind, description=agent.description,
        mcp_count=len(agent.mcp_ids), skill_count=len(agent.skill_ids), tool_count=len(agent.tool_ids),
        state=agent.state,
    )


def llm_profile_out(profile: LlmProfile) -> LlmProfileOut:
    plaintext = decrypt_secret(profile.encrypted_api_key) if profile.encrypted_api_key else None
    return LlmProfileOut(
        id=profile.id, name=profile.name, vendor=profile.vendor, model=profile.model,
        base_url=profile.base_url, key_masked=mask_secret(plaintext) if plaintext else "not set",
        active=profile.active, favorite=profile.favorite, rps=profile.rps, rpm=profile.rpm,
        context_window_k=profile.context_window_k, thinking=profile.thinking,
    )


def mcp_server_out(server: McpServer) -> McpServerOut:
    return McpServerOut(
        id=server.id, name=server.name, transport=server.transport, command=server.command,
        args=list(server.args or []), url=server.url, tool_count=server.tool_count,
        connected=server.connected, last_error=server.last_error,
    )


def mcp_tool_out(tool: McpTool) -> McpToolOut:
    return McpToolOut(id=tool.id, name=tool.name, description=tool.description)


def skill_out(skill: Skill) -> SkillOut:
    return SkillOut(
        id=skill.id, name=skill.name, description=skill.description, content=skill.content,
        enabled=skill.enabled, used_by=skill.used_by,
    )


def task_schedule_out(sched: TaskSchedule) -> TaskScheduleOut:
    return TaskScheduleOut(
        id=sched.id, company_id=sched.company_id, title=sched.title, target=sched.target, goal=sched.goal,
        llm_profile_id=sched.llm_profile_id, kind=sched.kind, interval_minutes=sched.interval_minutes,
        weekday=sched.weekday, time_of_day=sched.time_of_day, enabled=sched.enabled,
        last_run_at=sched.last_run_at, next_run_at=sched.next_run_at, run_count=sched.run_count,
    )


def tool_out(tool: Tool, *, calls_today: int) -> ToolOut:
    return ToolOut(
        id=tool.id, name=tool.name, category=tool.category, description=tool.description,
        dangerous=tool.dangerous, calls_today=calls_today,
    )



def chat_conversation_out(conv: Conversation, *, last_message: str, last_time) -> ChatConversationOut:
    return ChatConversationOut(
        id=conv.id, task_id=conv.task_id, agent_key=conv.agent_key, agent_name=conv.agent_name,
        title=conv.title, last_message=last_message, last_time=last_time, tokens_in=conv.tokens_in,
        tokens_out=conv.tokens_out, tokens_cache=conv.tokens_cache, group=conv.group, state=conv.state,
    )


def chat_message_out(message: Message) -> ChatMessageOut:
    return ChatMessageOut(
        id=message.id, conversation_id=message.conversation_id, role=message.role,
        tool_name=message.tool_name, content=message.content, time=message.created_at,
    )

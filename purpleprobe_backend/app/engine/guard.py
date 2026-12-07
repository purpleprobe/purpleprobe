"""Guardrails: matched before every tool call, exactly mirroring the Angular InterceptRule model
(priority order, first match wins). This is the actual safety boundary for tool execution - the
orchestrator calls evaluate() before running anything and must honour "deny" (skip) and "ask"
(create an Approval and wait) before "allow" (run it).
"""
import fnmatch
import re
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.guardrails import InterceptRule


@dataclass
class GuardResult:
    policy: str  # allow|ask|deny
    rule: InterceptRule | None


async def evaluate(db: AsyncSession, org_id: str, target: str, text: str) -> GuardResult:
    stmt = (
        select(InterceptRule)
        .where(InterceptRule.org_id == org_id, InterceptRule.target == target, InterceptRule.enabled.is_(True))
        .order_by(InterceptRule.priority.asc())
    )
    rules = (await db.execute(stmt)).scalars().all()
    for rule in rules:
        if _matches(rule.match_type, rule.pattern, text):
            return GuardResult(policy=rule.policy, rule=rule)
    return GuardResult(policy="allow", rule=None)


def _matches(match_type: str, pattern: str, text: str) -> bool:
    try:
        if match_type == "regex":
            return re.search(pattern, text, re.IGNORECASE) is not None
        if match_type == "glob":
            return fnmatch.fnmatch(text, pattern)
        return pattern.lower() in text.lower()  # "string"
    except re.error:
        return False

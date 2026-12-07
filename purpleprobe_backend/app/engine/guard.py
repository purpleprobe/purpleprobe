"""Guardrails: matched before every tool call, exactly mirroring the Angular InterceptRule model
(priority order, first match wins). This is the actual safety boundary for tool execution - the
orchestrator calls evaluate() before running anything and must honour "deny" (skip) and "ask"
(create an Approval and wait) before "allow" (run it).

SECURITY: HIGH-04 fix - Uses regex module with timeout to prevent ReDoS attacks.
"""
import fnmatch
import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.guardrails import InterceptRule

# Try to import regex module with timeout support, fall back to re if not available
try:
    import regex
    HAS_REGEX_MODULE = True
except ImportError:
    import re
    HAS_REGEX_MODULE = False
    logging.warning(
        "regex module not found. Using standard re module without timeout protection. "
        "Install with: pip install regex"
    )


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
    """
    Check if pattern matches text.

    HIGH-04 fix: Uses regex module with timeout to prevent ReDoS attacks.
    If regex module is not available, falls back to standard re with length checks.
    """
    try:
        if match_type == "regex":
            # Limit pattern and text length to prevent extreme cases
            if len(pattern) > 500:
                logging.warning(f"Regex pattern too long ({len(pattern)} chars), rejecting")
                return False
            if len(text) > 100000:
                logging.warning(f"Text too long for regex matching ({len(text)} chars), truncating")
                text = text[:100000]

            if HAS_REGEX_MODULE:
                # Use regex module with timeout (1 second)
                try:
                    compiled = regex.compile(pattern, regex.IGNORECASE, timeout=1.0)
                    return compiled.search(text) is not None
                except TimeoutError:
                    logging.warning(f"Regex pattern timed out, treating as no match: {pattern}")
                    return False
            else:
                # Fallback to standard re (less safe but still functional)
                import re
                return re.search(pattern, text, re.IGNORECASE) is not None

        if match_type == "glob":
            return fnmatch.fnmatch(text, pattern)

        # String matching (case-insensitive substring)
        return pattern.lower() in text.lower()

    except (regex.error if HAS_REGEX_MODULE else Exception) as e:
        logging.warning(f"Pattern matching error for pattern '{pattern}': {e}")
        return False
    except Exception as e:
        logging.error(f"Unexpected error in pattern matching: {e}")
        return False

"""Minimal async LLM client used to generate real worker/main-agent chat replies and task narration when
the org has an LlmProfile with a working key. Deliberately dependency-light (raw httpx against each
provider's REST API) rather than pulling in the Anthropic/OpenAI SDKs.

generate_reply never raises: on any failure it returns an LlmResult with `text=None` and a human-readable
`error`, so a bad/missing key never breaks the chat UI or a running task - the caller falls back to a
canned message and can log why the LLM wasn't used.

generate_tool_call (Phase 3) is the native tool-calling counterpart: instead of asking the model to write
JSON inside a text reply and parsing it with a regex, it sends the provider's real tool-calling API (
Anthropic tool_use / OpenAI-compatible function calling) and gets back structured ToolCall objects the
provider itself validated against the given schema - no prompt-injection-prone text parsing for this path.
Never raises either; an empty tool_calls list plus `error=None` just means the model replied with plain
text instead of calling a tool (the caller decides what that means), and a non-None `error` means the
call itself failed.
"""
import json
import logging
from dataclasses import dataclass, field

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret
from app.db.models.agents import LlmProfile

logger = logging.getLogger(__name__)

TIMEOUT = httpx.Timeout(60.0)


@dataclass
class LlmResult:
    text: str | None
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cache: int = 0
    error: str | None = None


@dataclass
class ToolSpec:
    """One tool the model may call. `parameters` is a JSON-Schema object body, e.g.
    {"properties": {"target": {"type": "string"}}, "required": ["target"]}."""
    name: str
    description: str
    parameters: dict = field(default_factory=lambda: {"properties": {}, "required": []})


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class ToolCallResult:
    text: str | None  # any plain text alongside (or instead of) tool calls
    tool_calls: list[ToolCall]
    tokens_in: int = 0
    tokens_out: int = 0
    tokens_cache: int = 0
    error: str | None = None


async def resolve_profile(db: AsyncSession, org_id: str, preferred_id: str | None = None) -> LlmProfile | None:
    """The task's own profile if it has a key, else the org's active profile, else any profile with a key."""
    if preferred_id:
        profile = await db.get(LlmProfile, preferred_id)
        if profile is not None and profile.org_id == org_id and profile.encrypted_api_key:
            return profile
    stmt = select(LlmProfile).where(LlmProfile.org_id == org_id, LlmProfile.encrypted_api_key.is_not(None))
    profiles = (await db.execute(stmt.order_by(LlmProfile.active.desc(), LlmProfile.favorite.desc()))).scalars().all()
    return profiles[0] if profiles else None


async def generate_reply(
    profile: LlmProfile, *, system_prompt: str, user_message: str, max_tokens: int = 700,
) -> LlmResult:
    api_key = decrypt_secret(profile.encrypted_api_key) if profile.encrypted_api_key else None
    if not api_key:
        return LlmResult(None, error="API key is missing or could not be decrypted (was ENCRYPTION_KEY changed?)")
    try:
        if profile.vendor == "Anthropic":
            return await _anthropic(profile, api_key, system_prompt, user_message, max_tokens)
        if profile.vendor in ("OpenAI", "DeepSeek", "Local"):
            return await _openai_compatible(profile, api_key, system_prompt, user_message, max_tokens)
        return LlmResult(None, error=f"unsupported vendor '{profile.vendor}'")
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:200].replace("\n", " ")
        logger.warning("LLM call failed: %s %s", exc.response.status_code, detail)
        return LlmResult(None, error=f"{profile.vendor} returned HTTP {exc.response.status_code}: {detail}")
    except (httpx.HTTPError, KeyError, ValueError, IndexError) as exc:
        logger.warning("LLM call failed: %r", exc)
        return LlmResult(None, error=f"{type(exc).__name__}: {exc}")


async def generate_tool_call(
    profile: LlmProfile, *, system_prompt: str, user_message: str, tools: list[ToolSpec], max_tokens: int = 500,
) -> ToolCallResult:
    api_key = decrypt_secret(profile.encrypted_api_key) if profile.encrypted_api_key else None
    if not api_key:
        return ToolCallResult(None, [], error="API key is missing or could not be decrypted (was ENCRYPTION_KEY changed?)")
    try:
        if profile.vendor == "Anthropic":
            return await _anthropic_tools(profile, api_key, system_prompt, user_message, tools, max_tokens)
        if profile.vendor in ("OpenAI", "DeepSeek", "Local"):
            return await _openai_tools(profile, api_key, system_prompt, user_message, tools, max_tokens)
        return ToolCallResult(None, [], error=f"unsupported vendor '{profile.vendor}'")
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:200].replace("\n", " ")
        logger.warning("LLM tool-call failed: %s %s", exc.response.status_code, detail)
        return ToolCallResult(None, [], error=f"{profile.vendor} returned HTTP {exc.response.status_code}: {detail}")
    except (httpx.HTTPError, KeyError, ValueError, IndexError) as exc:
        logger.warning("LLM tool-call failed: %r", exc)
        return ToolCallResult(None, [], error=f"{type(exc).__name__}: {exc}")


async def _anthropic(profile: LlmProfile, api_key: str, system_prompt: str, user_message: str, max_tokens: int) -> LlmResult:
    base_url = profile.base_url or "https://api.anthropic.com/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=TIMEOUT) as client:
        resp = await client.post(
            "/messages",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            json={
                "model": profile.model,
                "max_tokens": max_tokens,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_message}],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        return LlmResult(
            text="".join(block.get("text", "") for block in data.get("content", [])).strip() or None,
            tokens_in=usage.get("input_tokens", 0),
            tokens_out=usage.get("output_tokens", 0),
            tokens_cache=usage.get("cache_read_input_tokens", 0),
        )


async def _openai_compatible(profile: LlmProfile, api_key: str, system_prompt: str, user_message: str, max_tokens: int) -> LlmResult:
    base_url = profile.base_url or "https://api.openai.com/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=TIMEOUT) as client:
        resp = await client.post(
            "/chat/completions",
            headers={"Authorization": "Bearer " + api_key},
            json={
                "model": profile.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "max_tokens": max_tokens,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        return LlmResult(
            text=(data["choices"][0]["message"]["content"] or "").strip() or None,
            tokens_in=usage.get("prompt_tokens", 0),
            tokens_out=usage.get("completion_tokens", 0),
        )


def _tool_input_schema(spec: ToolSpec) -> dict:
    return {"type": "object", "properties": spec.parameters.get("properties", {}), "required": spec.parameters.get("required", [])}


async def _anthropic_tools(
    profile: LlmProfile, api_key: str, system_prompt: str, user_message: str, tools: list[ToolSpec], max_tokens: int,
) -> ToolCallResult:
    base_url = profile.base_url or "https://api.anthropic.com/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=TIMEOUT) as client:
        resp = await client.post(
            "/messages",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            json={
                "model": profile.model,
                "max_tokens": max_tokens,
                "system": system_prompt,
                "tools": [{"name": t.name, "description": t.description, "input_schema": _tool_input_schema(t)} for t in tools],
                "messages": [{"role": "user", "content": user_message}],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        text_parts: list[str] = []
        calls: list[ToolCall] = []
        for block in data.get("content", []):
            if block.get("type") == "text":
                text_parts.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                calls.append(ToolCall(id=block.get("id", ""), name=block.get("name", ""), arguments=block.get("input") or {}))
        return ToolCallResult(
            text="".join(text_parts).strip() or None,
            tool_calls=calls,
            tokens_in=usage.get("input_tokens", 0),
            tokens_out=usage.get("output_tokens", 0),
            tokens_cache=usage.get("cache_read_input_tokens", 0),
        )


async def _openai_tools(
    profile: LlmProfile, api_key: str, system_prompt: str, user_message: str, tools: list[ToolSpec], max_tokens: int,
) -> ToolCallResult:
    base_url = profile.base_url or "https://api.openai.com/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=TIMEOUT) as client:
        resp = await client.post(
            "/chat/completions",
            headers={"Authorization": "Bearer " + api_key},
            json={
                "model": profile.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "tools": [
                    {"type": "function", "function": {"name": t.name, "description": t.description, "parameters": _tool_input_schema(t)}}
                    for t in tools
                ],
                "tool_choice": "auto",
                "max_tokens": max_tokens,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        usage = data.get("usage", {})
        message = data["choices"][0]["message"]
        calls: list[ToolCall] = []
        for tc in message.get("tool_calls") or []:
            fn = tc.get("function", {})
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except (ValueError, TypeError):
                args = {}
            calls.append(ToolCall(id=tc.get("id", ""), name=fn.get("name", ""), arguments=args if isinstance(args, dict) else {}))
        return ToolCallResult(
            text=(message.get("content") or "").strip() or None,
            tool_calls=calls,
            tokens_in=usage.get("prompt_tokens", 0),
            tokens_out=usage.get("completion_tokens", 0),
        )

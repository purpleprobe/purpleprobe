"""Minimal async LLM client used to generate a real worker/main-agent chat reply when the org has an
active LlmProfile with a working key. Deliberately dependency-light (raw httpx against each provider's
REST API) rather than pulling in the Anthropic/OpenAI SDKs - this is the one call site, not a framework.
Falls back to a canned reply (caller's responsibility) on any failure, so a bad/missing key never breaks
the chat UI - it just means the reply isn't LLM-generated this time.
"""
import httpx

from app.core.crypto import decrypt_secret
from app.db.models.agents import LlmProfile

TIMEOUT = httpx.Timeout(30.0)


async def generate_reply(profile: LlmProfile, *, system_prompt: str, user_message: str) -> str | None:
    api_key = decrypt_secret(profile.encrypted_api_key) if profile.encrypted_api_key else None
    if not api_key:
        return None
    try:
        if profile.vendor == "Anthropic":
            return await _anthropic(profile, api_key, system_prompt, user_message)
        if profile.vendor in ("OpenAI", "DeepSeek", "Local"):
            return await _openai_compatible(profile, api_key, system_prompt, user_message)
    except (httpx.HTTPError, KeyError, ValueError, IndexError):
        return None
    return None


async def _anthropic(profile: LlmProfile, api_key: str, system_prompt: str, user_message: str) -> str:
    base_url = profile.base_url or "https://api.anthropic.com/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=TIMEOUT) as client:
        resp = await client.post(
            "/messages",
            headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
            json={
                "model": profile.model,
                "max_tokens": 600,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_message}],
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return "".join(block.get("text", "") for block in data.get("content", []))


async def _openai_compatible(profile: LlmProfile, api_key: str, system_prompt: str, user_message: str) -> str:
    base_url = profile.base_url or "https://api.openai.com/v1"
    async with httpx.AsyncClient(base_url=base_url, timeout=TIMEOUT) as client:
        resp = await client.post(
            "/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": profile.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                "max_tokens": 600,
            },
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

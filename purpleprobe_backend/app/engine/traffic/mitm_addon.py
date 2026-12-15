"""mitmproxy addon - run via `mitmdump -s mitm_addon.py` (see app/engine/traffic/manager.py, which starts
it with the right env vars: PP_API_BASE, PP_TOKEN, PP_ORG_ID). This is what turns the always-existing but
previously-unfed TrafficEntry model (app/db/models/traffic.py) into a real live capture feed.

Deliberately standalone: this runs in mitmproxy's own isolated venv, in its own process, and only ever
talks to the API over plain HTTP (httpx) - it must never import anything from this app's own package
(SQLAlchemy/FastAPI etc.), so a crash in the addon can't take the API down and a crash in the API can't
take a live-proxied connection down either. Body truncation/binary-detection logic is intentionally
duplicated in miniature from app/engine/traffic/bodies.py for that same reason (keep this file import-free
beyond mitmproxy + httpx).

Guard enforcement happens here in real time, not just after the fact: request() calls /traffic/check
("input" stage) before the request reaches the target, and response() calls it again ("output" stage)
before the (buffered-by-default) response reaches the client - either stage can replace the flow with a
synthetic 403 instead of forwarding, which is how e.g. the seeded "Cloud metadata endpoint blocked" rule
(target=output, pattern=169.254.169.254) becomes a real live block instead of a rule that only ever
mattered for tool commands.
"""
import os

import httpx
from mitmproxy import http

API_BASE = os.environ.get("PP_API_BASE", "http://127.0.0.1:8787/api")
TOKEN = os.environ.get("PP_TOKEN", "")
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
CHECK_TIMEOUT = httpx.Timeout(3.0)
INGEST_TIMEOUT = httpx.Timeout(5.0)
MAX_BODY_BYTES = 200_000
TEXTUAL_MARKERS = ("text/", "json", "xml", "javascript", "x-www-form-urlencoded", "graphql")


def _prepare_body(body: bytes | None, content_type: str) -> tuple[str | None, bool]:
    if not body:
        return None, False
    ct = (content_type or "").lower()
    binary = (ct and not any(m in ct for m in TEXTUAL_MARKERS)) or b"\x00" in body[:1024]
    if binary:
        return f"[binary content: {content_type or 'unknown'}, {len(body)} bytes]", False
    truncated = len(body) > MAX_BODY_BYTES
    text = body[:MAX_BODY_BYTES].decode("utf-8", errors="replace")
    return (text + "\n...[truncated]" if truncated else text), truncated


async def _check(stage: str, text: str) -> str:
    """Returns the guard policy ("allow"/"ask"/"deny") for this stage, failing open (allow) on any error -
    a dead API must never block the operator's own live traffic."""
    if not TOKEN:
        return "allow"
    try:
        async with httpx.AsyncClient(timeout=CHECK_TIMEOUT) as client:
            resp = await client.post(f"{API_BASE}/traffic/check", headers=HEADERS, json={"stage": stage, "text": text[:50_000]})
            if resp.status_code == 200:
                return resp.json().get("policy", "allow")
    except httpx.HTTPError:
        pass
    return "allow"


def _blocked_response(stage: str) -> http.Response:
    return http.Response.make(
        403, f"Blocked by a PurpleProbe intercept rule ({stage}).".encode(),
        {"Content-Type": "text/plain"},
    )


class Capture:
    async def request(self, flow: "http.HTTPFlow") -> None:
        req = flow.request
        preview = f"{req.method} {req.pretty_url}\n" + "\n".join(f"{k}: {v}" for k, v in req.headers.items())
        policy = await _check("input", preview)
        if policy == "deny":
            flow.response = _blocked_response("input")
            flow.metadata["pp_blocked"] = "input"

    async def response(self, flow: "http.HTTPFlow") -> None:
        if flow.response is None:
            return
        req, resp = flow.request, flow.response
        blocked_stage = flow.metadata.get("pp_blocked")

        if not blocked_stage:
            preview = "\n".join(f"{k}: {v}" for k, v in resp.headers.items()) + "\n\n" + (resp.get_text(strict=False) or "")
            policy = await _check("output", preview)
            if policy == "deny":
                flow.response = _blocked_response("output")
                flow.metadata["pp_blocked"] = "output"
                resp = flow.response

        req_body, req_trunc = _prepare_body(req.raw_content, req.headers.get("content-type", ""))
        resp_body, resp_trunc = _prepare_body(resp.raw_content, resp.headers.get("content-type", ""))
        duration_ms = None
        if req.timestamp_start and resp.timestamp_end:
            duration_ms = int((resp.timestamp_end - req.timestamp_start) * 1000)

        payload = {
            "host": req.pretty_host,
            "method": req.method,
            "url": req.pretty_url,
            "status": resp.status_code,
            "contentType": resp.headers.get("content-type", ""),
            "sizeBytes": len(resp.raw_content or b""),
            "flagged": bool(flow.metadata.get("pp_blocked")),
            "requestHeaders": dict(req.headers),
            "requestBody": req_body,
            "requestBodyTruncated": req_trunc,
            "responseHeaders": dict(resp.headers),
            "responseBody": resp_body,
            "responseBodyTruncated": resp_trunc,
            "durationMs": duration_ms,
        }
        if not TOKEN:
            return
        try:
            async with httpx.AsyncClient(timeout=INGEST_TIMEOUT) as client:
                await client.post(f"{API_BASE}/traffic", headers=HEADERS, json=payload)
        except httpx.HTTPError:
            pass  # never let an ingestion failure break the live connection


addons = [Capture()]

"""Lightweight recon tool: a single HTTP GET used to inspect response status/headers for common web
misconfigurations (missing security headers, verbose server banners). Runs in-process via httpx, not
through app/engine/tools/sandbox.py - no Docker/local binary needed, so it's always available regardless
of Settings.sandbox_mode, unlike nmap/sqlmap.
"""
import httpx

from app.engine.tools.sandbox import ToolResult

SECURITY_HEADERS = (
    "strict-transport-security", "content-security-policy", "x-frame-options",
    "x-content-type-options", "referrer-policy",
)


async def run(url: str, timeout: int = 20) -> ToolResult:
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
            resp = await client.get(url, headers={"User-Agent": "PurpleProbe/1.0 (authorized security test)"})
    except httpx.HTTPError as exc:
        return ToolResult(None, "", str(exc), error="request_failed")

    present = {h.lower() for h in resp.headers}
    missing = [h for h in SECURITY_HEADERS if h not in present]
    lines = [
        f"GET {url} -> {resp.status_code}",
        f"Content-Type: {resp.headers.get('content-type', '(none)')}",
        f"Content-Length: {len(resp.content)}",
        f"Server header: {resp.headers.get('server') or '(not disclosed)'}",
        f"Missing security headers: {', '.join(missing) if missing else 'none'}",
    ]
    return ToolResult(exit_code=0, stdout="\n".join(lines), stderr="", error=None)


def notable_findings(stdout: str) -> list[str]:
    """Lines worth surfacing as a low-severity finding, so the caller doesn't have to re-parse prose."""
    return [line for line in stdout.splitlines() if line.startswith("Missing security headers:") and "none" not in line]

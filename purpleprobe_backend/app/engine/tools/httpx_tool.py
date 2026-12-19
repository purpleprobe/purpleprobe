"""Builds/parses a ProjectDiscovery httpx run against a single URL or host: live-check plus fingerprinting
(status code, page title, web server, detected technologies, redirect target, CDN). It is recon, not
vulnerability testing - it tells the planner what is actually running so later tools (nuclei, sqlmap) can
be aimed better, and it records the result as a discovery plus an endpoint asset, never as a finding.

Not to be confused with the Python `httpx` library used in-process by http_probe.py: this is the
standalone Go CLI. Kali packages it as `httpx-toolkit`; Dockerfile.toolbox symlinks it to `httpx`. Local
mode (SANDBOX_MODE=local) looks for the binary on PATH or in <backend>/tools/httpx/ (see README).
Conservative on purpose: one target, rate-limited, short timeout, no wordlists, no path brute forcing.
"""
import json


def build_command(url: str) -> list[str]:
    return [
        "httpx", "-u", url,
        "-json", "-silent", "-no-color", "-duc",
        "-status-code", "-title", "-web-server", "-tech-detect", "-content-type", "-location", "-cdn",
        "-follow-redirects", "-max-redirects", "3",
        "-timeout", "15", "-retries", "1", "-rate-limit", "5",
    ]


def parse_results(stdout: str) -> list[dict]:
    """httpx -json prints one JSON object per probed target, nothing when the target doesn't respond.
    Returns [{url, status_code, title, webserver, tech, content_type, location, cdn, port}, ...];
    unparseable/blank lines are skipped rather than failing the whole run."""
    results = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(event, dict) or event.get("failed"):
            continue
        port = str(event.get("port") or "")
        results.append({
            "url": event.get("url") or event.get("input") or "",
            "status_code": event.get("status_code") or event.get("status-code"),
            "title": (event.get("title") or "").strip(),
            "webserver": event.get("webserver") or "",
            "tech": [str(t) for t in (event.get("tech") or [])],
            "content_type": event.get("content_type") or event.get("content-type") or "",
            "location": event.get("location") or "",
            "cdn": event.get("cdn_name") or "",
            "port": int(port) if port.isdigit() else None,
        })
    return results


def summarize(results: list[dict]) -> str:
    """One readable block per responding target - used as the discovery detail and the narration input."""
    if not results:
        return "No HTTP(S) response from the target on this pass."
    blocks = []
    for r in results:
        lines = [f"{r['url']} -> {r['status_code']}"]
        if r["title"]:
            lines.append(f"Title: {r['title']}")
        if r["webserver"]:
            lines.append(f"Web server: {r['webserver']}")
        if r["tech"]:
            lines.append(f"Technologies: {', '.join(r['tech'])}")
        if r["content_type"]:
            lines.append(f"Content-Type: {r['content_type']}")
        if r["location"]:
            lines.append(f"Redirects to: {r['location']}")
        if r["cdn"]:
            lines.append(f"CDN/WAF: {r['cdn']}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)

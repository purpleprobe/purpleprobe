"""Builds/parses a ProjectDiscovery katana run against a single URL: a shallow web crawl that maps the
pages, forms, scripts and API endpoints the target links to. It is recon, not vulnerability testing -
it tells the planner which URLs and parameters actually exist so later tools (nuclei, sqlmap) can be aimed
at real endpoints, and it records the result as a discovery plus endpoint assets, never as a finding.

Stays on the exact host it was pointed at (-fs fqdn): links to other hosts are not followed, so the crawl
cannot wander out of the engagement's scope. Conservative on purpose: depth 2, rate-limited, bounded
run time, static files skipped, no form submission and no brute forcing.

Runs inside Settings.sandbox_image (see Dockerfile.toolbox; Kali packages it as `katana`). Local mode
(SANDBOX_MODE=local) looks for the binary on PATH or in <backend>/tools/katana/ (see README).
"""
import json
from urllib.parse import urlparse

MAX_ENDPOINTS = 150  # per run, so a large site can't flood the asset table
STATIC_EXTENSIONS = "png,jpg,jpeg,gif,svg,ico,webp,woff,woff2,ttf,eot,css,mp3,mp4,avi,pdf,zip"


def build_command(url: str) -> list[str]:
    # -ct (crawl duration) keeps katana comfortably under Settings.sandbox_timeout_seconds so it exits
    # cleanly with what it has instead of being hard-killed by the sandbox.
    return [
        "katana", "-u", url,
        "-jsonl", "-silent", "-no-color", "-duc",
        "-depth", "2", "-fs", "fqdn", "-jc",
        "-ef", STATIC_EXTENSIONS,
        "-rate-limit", "10", "-concurrency", "5", "-timeout", "10", "-crawl-duration", "180s",
    ]


def parse_endpoints(stdout: str, host: str = "") -> list[dict]:
    """katana -jsonl prints one JSON object per discovered request: {"request": {"method", "endpoint",
    "tag", "attribute", "source"}, ...}. Returns [{url, method, tag, has_params}, ...], deduplicated and,
    when `host` is given, restricted to that exact hostname; unparseable/blank lines are skipped rather
    than failing the whole run."""
    host = host.lower()
    seen: set[str] = set()
    results = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        request = event.get("request") if isinstance(event, dict) else None
        if not isinstance(request, dict):
            continue
        endpoint = str(request.get("endpoint") or "").strip()
        if not endpoint.startswith(("http://", "https://")) or endpoint in seen:
            continue
        try:
            parsed = urlparse(endpoint)
        except ValueError:
            continue
        if host and (parsed.hostname or "").lower() != host:
            continue
        seen.add(endpoint)
        results.append({
            "url": endpoint,
            "method": str(request.get("method") or "GET").upper(),
            "tag": str(request.get("tag") or ""),
            "has_params": bool(parsed.query),
        })
        if len(results) >= MAX_ENDPOINTS:
            break
    return results


def summarize(results: list[dict], target: str) -> str:
    if not results:
        return f"katana found no crawlable endpoints on {target} on this pass."
    with_params = [r["url"] for r in results if r["has_params"]]
    plain = [r["url"] for r in results if not r["has_params"]]
    lines = [f"{len(results)} endpoint(s) found on {target}, {len(with_params)} with query parameters."]
    if with_params:
        lines.append("With parameters: " + ", ".join(with_params[:25]))
    if plain:
        lines.append("Other pages: " + ", ".join(plain[:25]))
    return "\n".join(lines)

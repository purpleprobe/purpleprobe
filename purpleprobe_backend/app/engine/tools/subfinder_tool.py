"""Builds/parses a ProjectDiscovery subfinder run against one domain: passive subdomain enumeration from
public sources (certificate transparency, DNS datasets, search engines, ...). Passive means it never sends
a packet to the target itself, so it is the lowest-risk recon step there is - but the names it returns
may sit outside the engagement's scope, so they are recorded as untested `subdomain` assets for the
operator to review, never fed straight into active tools.

Runs inside Settings.sandbox_image (see Dockerfile.toolbox; Kali packages it as `subfinder`). Local mode
(SANDBOX_MODE=local) looks for the binary on PATH or in <backend>/tools/subfinder/ (see README).
Conservative on purpose: default (non-"-all") sources only, rate-limited, bounded run time.
"""
import json
from urllib.parse import urlparse

MAX_SUBDOMAINS = 200  # per run, so one wildcard-heavy domain can't flood the asset table


def target_domain(target: str) -> str:
    """The bare domain subfinder is run against - the planner may hand us a URL or host:port."""
    raw = target.strip()
    try:
        host = urlparse(raw if "://" in raw else f"https://{raw}").hostname or ""
    except ValueError:
        return ""
    return host.lower().rstrip(".")


def build_command(target: str) -> list[str]:
    # -max-time (minutes) keeps subfinder comfortably under Settings.sandbox_timeout_seconds so it exits
    # cleanly with what it has instead of being hard-killed by the sandbox.
    return [
        "subfinder", "-d", target_domain(target),
        "-json", "-silent", "-no-color", "-duc",
        "-timeout", "20", "-max-time", "3", "-rate-limit", "10",
    ]


def parse_subdomains(stdout: str, domain: str) -> list[dict]:
    """subfinder -json prints one JSON object per discovered name: {"host": ..., "source": [...]}.
    Returns [{host, sources}, ...], deduplicated and restricted to `domain` and its subdomains;
    unparseable/blank lines are skipped rather than failing the whole run."""
    domain = domain.lower()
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
        if not isinstance(event, dict):
            continue
        host = str(event.get("host") or "").strip().lower().rstrip(".")
        if not host or host in seen or not (host == domain or host.endswith(f".{domain}")):
            continue
        seen.add(host)
        sources = event.get("source") or []
        results.append({"host": host, "sources": [str(s) for s in sources] if isinstance(sources, list) else [str(sources)]})
        if len(results) >= MAX_SUBDOMAINS:
            break
    return results


def summarize(results: list[dict], domain: str) -> str:
    if not results:
        return f"No subdomains of {domain} found from passive sources on this pass."
    return f"{len(results)} subdomain(s) of {domain}: " + ", ".join(r["host"] for r in results)

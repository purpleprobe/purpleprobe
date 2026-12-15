"""Builds/parses a nuclei run against a single URL. Template-based vulnerability scanning (CVEs,
misconfigurations, exposed panels, default credentials, etc.) - a genuinely different signal from nmap
(port/service discovery) or sqlmap (SQL injection only). Kept to a conservative, non-intrusive template
set (-tags) by default, same spirit as nmap_tool's top-20-ports choice - raising it to the full template
set is a deliberate, logged operator choice via the goal/scope, not a default.

Unlike nmap/sqlmap, nuclei is not installed inside Settings.sandbox_image's Kali-based toolbox by default
in this dev environment - see Dockerfile.toolbox (apt installs it there for docker mode) and
app/engine/tools/sandbox.py's local-mode PATH fallback (a Windows binary release unzipped into
tools/nuclei/, not committed - see README "nuclei setup").
"""
import json

# A conservative first pass: CVEs, obvious misconfigurations and exposed panels - not nuclei's full
# ~10k template catalog (intrusive-by-default tags like "fuzz" or "dos" are intentionally excluded).
DEFAULT_TAGS = "cve,exposure,misconfiguration,default-login,tech"


def build_command(url: str) -> list[str]:
    # -mt caps nuclei's own run time comfortably under Settings.sandbox_timeout_seconds (300s default) so
    # it exits cleanly with whatever it found so far instead of the sandbox hard-killing it mid-write.
    return ["nuclei", "-u", url, "-tags", DEFAULT_TAGS, "-jsonl", "-silent", "-no-color", "-mt", "4m"]


def parse_findings(stdout: str) -> list[dict]:
    """nuclei -jsonl prints one JSON object per matched template, nothing when there are no matches.
    Returns [{template, name, severity, matched_at}, ...] - unparseable/blank lines are skipped rather
    than failing the whole run (nuclei interleaves the occasional non-JSON status line even with -silent)."""
    results = []
    for line in stdout.splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        info = event.get("info") or {}
        results.append({
            "template": event.get("template-id", "unknown"),
            "name": info.get("name", event.get("template-id", "unknown")),
            "severity": (info.get("severity") or "info").lower(),
            "matched_at": event.get("matched-at", event.get("host", "")),
        })
    return results


# nuclei's own severities; mapped 1:1 onto PurpleProbe's Finding.severity except "info"/"unknown", which
# are recorded as discoveries, not findings (same editorial line http_probe.py already draws for
# "notable" vs. "fine" header checks).
SEVERITY_TO_FINDING = {"critical": "critical", "high": "high", "medium": "medium", "low": "low"}

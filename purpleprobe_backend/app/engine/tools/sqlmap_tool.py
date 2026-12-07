"""Builds/parses an sqlmap run against a single URL. --batch (never prompt), --level=1 --risk=1 (the
least invasive pass) - raising either is a deliberate, logged operator choice, not a default.
Runs inside Settings.sandbox_image (see Dockerfile.toolbox) - not its own image.
"""


def build_command(url: str) -> list[str]:
    return ["sqlmap", "-u", url, "--batch", "--level=1", "--risk=1", "--random-agent"]


def is_vulnerable(stdout: str) -> bool:
    lowered = stdout.lower()
    return "is vulnerable" in lowered or "parameter" in lowered and "injectable" in lowered

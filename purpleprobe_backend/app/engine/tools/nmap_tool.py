"""Builds/parses an nmap run. Kept deliberately light (top-20 ports, service detection, no -A/-T5) so a
per-task container finishes well inside the sandbox timeout and doesn't look like an aggressive scan to
the target's own monitoring - same spirit as ARTEX's worker agent picking a conservative first pass.
Runs inside Settings.sandbox_image (see Dockerfile.toolbox) - not its own image.
"""
import re


def build_command(target: str) -> list[str]:
    return ["nmap", "-sV", "-Pn", "--top-ports", "20", target]


def parse_open_ports(stdout: str) -> list[dict]:
    """Returns [{port, protocol, service}, ...] for lines like '80/tcp open  http'."""
    results = []
    for line in stdout.splitlines():
        m = re.match(r"^(\d+)/(tcp|udp)\s+open\s+(\S+)", line.strip())
        if m:
            results.append({"port": int(m.group(1)), "protocol": m.group(2), "service": m.group(3)})
    return results

"""Tool execution for nmap/sqlmap, in one of two modes (Settings.sandbox_mode):

- "docker" (default): container-per-task sandboxing. Each tool invocation runs in its own short-lived
  container with no network by default, then explicitly connects it to a tightly-scoped bridge network
  for the run - never the host network, and never another tenant's container.
- "local": opt-in dev fallback for machines without Docker. Runs the tool binary directly on the host
  via subprocess if it's on PATH (nmap from nmap.org, sqlmap via `pip install sqlmap`). No container
  isolation and the process runs with the API/worker's own privileges - do not use in production.

docker-py and subprocess are sync; every call here goes through asyncio.to_thread so it doesn't block
the event loop. If the tool can't run (Docker daemon unreachable, binary not installed), every call
fails closed with a ToolResult.error code instead of raising - the orchestrator turns that into a
clearly-labelled "couldn't run for real" log line rather than crashing.
"""
import asyncio
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings


@dataclass
class ToolResult:
    exit_code: int | None
    stdout: str
    stderr: str
    error: str | None = None  # "docker_unavailable" | "tool_not_installed" | "timeout" | None


def _run_sync(image: str, command: list[str], timeout: int) -> ToolResult:
    try:
        import docker
        from docker.errors import DockerException
    except ImportError:
        return ToolResult(None, "", "", error="docker_package_missing")

    settings = get_settings()
    try:
        client = docker.from_env() if not settings.docker_host else docker.DockerClient(base_url=settings.docker_host)
        client.ping()
    except Exception:
        return ToolResult(None, "", "", error="docker_unavailable")

    container = None
    try:
        container = client.containers.run(
            image,
            command,
            network_disabled=False,
            network=settings.sandbox_network if settings.sandbox_network != "none" else None,
            mem_limit="512m",
            nano_cpus=1_000_000_000,  # 1 CPU
            detach=True,
            remove=False,
        )
        try:
            result = container.wait(timeout=timeout)
            exit_code = result.get("StatusCode")
        except Exception:
            container.kill()
            return ToolResult(None, "", "", error="timeout")
        logs = container.logs(stdout=True, stderr=True).decode("utf-8", errors="replace")
        return ToolResult(exit_code=exit_code, stdout=logs, stderr="", error=None)
    except DockerException as exc:
        return ToolResult(None, "", str(exc), error="docker_unavailable")
    finally:
        if container is not None:
            try:
                container.remove(force=True)
            except Exception:
                pass


def _run_local_sync(command: list[str], timeout: int) -> ToolResult:
    """SANDBOX_MODE=local: run the tool binary directly on this host. Dev-only - no isolation."""
    # Search PATH plus the running interpreter's own Scripts/bin dir, so pip-installed console
    # scripts (e.g. sqlmap) are found even when the venv isn't activated.
    search_path = os.path.dirname(sys.executable) + os.pathsep + os.environ.get("PATH", "")
    # Windows: also try nmap's default install dirs, since a running process may not see a fresh PATH edit.
    for var in ("ProgramFiles(x86)", "ProgramFiles"):
        if os.environ.get(var):
            search_path += os.pathsep + os.path.join(os.environ[var], "Nmap")
    # nuclei has no installer/apt package on Windows - README documents unzipping a GitHub release
    # binary into <repo>/tools/nuclei/ (sibling of this project's own app/ dir), so look there too.
    project_root = Path(__file__).resolve().parents[3]
    search_path += os.pathsep + str(project_root / "tools" / "nuclei")
    search_path += os.pathsep + str(project_root / "tools" / "httpx")
    search_path += os.pathsep + str(project_root / "tools" / "subfinder")
    search_path += os.pathsep + str(project_root / "tools" / "katana")
    binary = shutil.which(command[0], path=search_path)
    if binary is None:
        return ToolResult(None, "", f"'{command[0]}' is not installed or not on PATH", error="tool_not_installed")
    try:
        proc = subprocess.run(
            [binary, *command[1:]],
            capture_output=True, text=True, timeout=timeout,
            errors="replace", shell=False,
        )
    except subprocess.TimeoutExpired as exc:
        partial = exc.stdout if isinstance(exc.stdout, str) else (exc.stdout or b"").decode("utf-8", errors="replace")
        return ToolResult(None, partial, "", error="timeout")
    return ToolResult(exit_code=proc.returncode, stdout=proc.stdout, stderr=proc.stderr, error=None)


async def run_in_sandbox(image: str, command: list[str], timeout: int | None = None) -> ToolResult:
    settings = get_settings()
    effective_timeout = timeout or settings.sandbox_timeout_seconds
    if settings.sandbox_mode == "local":
        return await asyncio.to_thread(_run_local_sync, command, effective_timeout)
    return await asyncio.to_thread(_run_sync, image, command, effective_timeout)

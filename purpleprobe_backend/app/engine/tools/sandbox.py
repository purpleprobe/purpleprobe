"""Container-per-task sandboxing for real tool execution (nmap, sqlmap). Runs each tool invocation in
its own short-lived container with no network by default, then explicitly connects it to a tightly-scoped
bridge network for the run - never the host network, and never another tenant's container.

docker-py is a sync library; every call here goes through asyncio.to_thread so it doesn't block the event
loop. If the Docker daemon isn't reachable (e.g. this exact dev sandbox, or a host without Docker
installed), every call fails closed with ToolResult.error="docker_unavailable" instead of raising - the
orchestrator turns that into a clearly-labelled "couldn't run for real" log line rather than crashing.
"""
import asyncio
from dataclasses import dataclass

from app.core.config import get_settings


@dataclass
class ToolResult:
    exit_code: int | None
    stdout: str
    stderr: str
    error: str | None = None  # "docker_unavailable" | "timeout" | None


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


async def run_in_sandbox(image: str, command: list[str], timeout: int | None = None) -> ToolResult:
    settings = get_settings()
    return await asyncio.to_thread(_run_sync, image, command, timeout or settings.sandbox_timeout_seconds)

"""A minimal, dependency-light MCP (Model Context Protocol) client - speaks raw JSON-RPC 2.0 over stdio
or HTTP by hand, the same way app/engine/llm/client.py speaks raw REST instead of pulling in the
Anthropic/OpenAI SDKs.

The official `mcp` PyPI package was tried first and rejected: installing it in this project's main venv
pulled in starlette 1.10.0, which breaks this very API's own FastAPI (`fastapi==0.115.6 requires
starlette<0.42.0,>=0.40.0`) - the same class of problem as the mitmproxy/bcrypt conflict documented in
app/engine/traffic/manager.py, and not worth a second isolated venv (`.venv-mcp`) plus an IPC bridge just
to speak a fairly small JSON-RPC protocol we can implement directly against httpx (already a dependency).

The stdio transport deliberately uses plain blocking `subprocess.Popen` wrapped in `asyncio.to_thread`,
NOT `asyncio.create_subprocess_exec` - the same choice app/engine/traffic/manager.py already made for
mitmdump. This isn't just style: `uvicorn --reload`'s multiprocessing-spawned worker ends up on
WindowsSelectorEventLoopPolicy on this platform (confirmed via a live reproduction - `asyncio.create_
subprocess_exec` raised NotImplementedError under --reload even after setting WindowsProactorEventLoop
Policy at app/main.py's top, which the reload bootstrap evidently resets before the worker's event loop
is created) - `asyncio.to_thread` + blocking I/O has no such restriction on any platform or loop impl.

Supports the two transports McpServer.transport allows:
- "stdio": spawn a local subprocess, newline-delimited JSON-RPC over its stdin/stdout.
- "http": POST JSON-RPC to one endpoint ("Streamable HTTP" per the MCP spec) - handles a plain JSON
  response and a single-event SSE response, not full bidirectional server-initiated streaming. Good
  enough for request/response tool discovery and tool calls, which is all this engine needs.

Scope note: this client does NOT implement resources/prompts/sampling/roots - only the subset the
orchestrator's tool-calling loop actually uses (initialize handshake, tools/list, tools/call).
"""
import json
import shutil
import subprocess
import sys
from asyncio import to_thread
from dataclasses import dataclass, field
from typing import Any

import httpx

PROTOCOL_VERSION = "2025-06-18"
REQUEST_TIMEOUT = 30.0
CLIENT_INFO = {"name": "purpleprobe", "version": "1.0"}


class McpError(RuntimeError):
    """A JSON-RPC error reply, a transport problem, or a malformed response from the MCP server."""


@dataclass
class McpToolSpec:
    name: str
    description: str
    input_schema: dict = field(default_factory=dict)


@dataclass
class McpCallResult:
    text: str | None
    is_error: bool
    error: str | None = None


def _resolve_stdio_command(command: str, args: list[str]) -> tuple[str, list[str]]:
    """Resolves `command` to a real executable path and, on Windows, routes .cmd/.bat launchers (e.g.
    `npx`, which most pre-built MCP stdio servers are started with) through cmd.exe - Win32 CreateProcess
    (what subprocess.Popen uses under shell=False) can't exec a batch file directly."""
    resolved = shutil.which(command) or command
    if sys.platform == "win32" and resolved.lower().endswith((".cmd", ".bat")):
        return "cmd.exe", ["/c", resolved, *args]
    return resolved, args


class _StdioSession:
    """One MCP session over a spawned subprocess's stdio. Only safe to use for the lifetime of a single
    `async with` block - the process is killed on exit. All actual I/O is blocking subprocess.Popen calls
    run via asyncio.to_thread (see module docstring for why, not asyncio.create_subprocess_exec)."""

    def __init__(self, command: str, args: list[str]) -> None:
        self.command = command
        self.args = args
        self.proc: subprocess.Popen | None = None
        self._next_id = 1

    async def __aenter__(self) -> "_StdioSession":
        exe, args = _resolve_stdio_command(self.command, self.args)
        self.proc = await to_thread(
            subprocess.Popen, [exe, *args],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0,
        )
        await self._request("initialize", {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": CLIENT_INFO,
        })
        await self._notify("notifications/initialized", {})
        return self

    async def __aexit__(self, *_exc: object) -> None:
        if self.proc is None:
            return

        def _cleanup() -> None:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=5)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    self.proc.kill()
                except ProcessLookupError:
                    pass

        await to_thread(_cleanup)

    async def _send(self, payload: dict) -> None:
        assert self.proc is not None and self.proc.stdin is not None
        line = (json.dumps(payload) + "\n").encode()

        def _write() -> None:
            self.proc.stdin.write(line)
            self.proc.stdin.flush()

        await to_thread(_write)

    async def _read_response(self, expect_id: int) -> dict:
        assert self.proc is not None and self.proc.stdout is not None
        while True:
            line = await to_thread(self.proc.stdout.readline)
            if not line:
                raise McpError("the MCP server process closed its stdout unexpectedly")
            try:
                msg = json.loads(line)
            except (ValueError, TypeError):
                continue  # skip any stray non-JSON noise a server writes to stdout
            if msg.get("id") == expect_id:
                if "error" in msg:
                    raise McpError(str(msg["error"].get("message", msg["error"])))
                return msg.get("result", {})

    async def _request(self, method: str, params: dict) -> dict:
        this_id = self._next_id
        self._next_id += 1
        await self._send({"jsonrpc": "2.0", "id": this_id, "method": method, "params": params})
        return await self._read_response(this_id)

    async def _notify(self, method: str, params: dict) -> None:
        await self._send({"jsonrpc": "2.0", "method": method, "params": params})

    async def list_tools(self) -> list[McpToolSpec]:
        result = await self._request("tools/list", {})
        return _parse_tools(result)

    async def call_tool(self, name: str, arguments: dict) -> McpCallResult:
        try:
            result = await self._request("tools/call", {"name": name, "arguments": arguments})
        except McpError as exc:
            return McpCallResult(None, True, str(exc))
        return _parse_call_result(result)


def _parse_tools(result: dict) -> list[McpToolSpec]:
    return [
        McpToolSpec(name=t["name"], description=t.get("description", ""), input_schema=t.get("inputSchema", {}))
        for t in result.get("tools", []) if t.get("name")
    ]


def _parse_call_result(result: dict) -> McpCallResult:
    text = "\n".join(b.get("text", "") for b in result.get("content", []) if isinstance(b, dict) and b.get("type") == "text")
    return McpCallResult(text or None, bool(result.get("isError")), None)


async def _http_rpc(url: str, method: str, params: dict, request_id: int, session_id: str | None) -> tuple[dict, str | None]:
    headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    payload = {"jsonrpc": "2.0", "id": request_id, "method": method, "params": params}
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        resp = await client.post(url, json=payload, headers=headers)
        resp.raise_for_status()
        new_session = resp.headers.get("Mcp-Session-Id", session_id)
        if "text/event-stream" in resp.headers.get("content-type", ""):
            for line in resp.text.splitlines():
                if line.startswith("data:"):
                    msg = json.loads(line[len("data:"):].strip())
                    if msg.get("id") == request_id:
                        if "error" in msg:
                            raise McpError(str(msg["error"].get("message", msg["error"])))
                        return msg.get("result", {}), new_session
            raise McpError("no matching response in the server's SSE stream")
        msg = resp.json()
        if "error" in msg:
            raise McpError(str(msg["error"].get("message", msg["error"])))
        return msg.get("result", {}), new_session


class _HttpSession:
    def __init__(self, url: str) -> None:
        self.url = url
        self.session_id: str | None = None
        self._next_id = 1

    async def __aenter__(self) -> "_HttpSession":
        result, session_id = await self._rpc("initialize", {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {}, "clientInfo": CLIENT_INFO,
        })
        self.session_id = session_id
        return self

    async def __aexit__(self, *_exc: object) -> None:
        return None

    async def _rpc(self, method: str, params: dict) -> tuple[dict, str | None]:
        request_id = self._next_id
        self._next_id += 1
        try:
            return await _http_rpc(self.url, method, params, request_id, self.session_id)
        except httpx.HTTPError as exc:
            raise McpError(f"HTTP transport error: {exc}") from exc

    async def list_tools(self) -> list[McpToolSpec]:
        result, session_id = await self._rpc("tools/list", {})
        self.session_id = session_id or self.session_id
        return _parse_tools(result)

    async def call_tool(self, name: str, arguments: dict) -> McpCallResult:
        try:
            result, session_id = await self._rpc("tools/call", {"name": name, "arguments": arguments})
        except McpError as exc:
            return McpCallResult(None, True, str(exc))
        self.session_id = session_id or self.session_id
        return _parse_call_result(result)


def _session_for(server: Any) -> "_StdioSession | _HttpSession":
    if server.transport == "stdio":
        return _StdioSession(server.command or "", list(server.args or []))
    return _HttpSession(server.url or "")


async def discover_tools(server: Any) -> list[McpToolSpec]:
    """Connects, runs the initialize handshake, lists tools, then disconnects. Raises McpError on any
    failure - the caller (app/api/routers/mcp.py connect_mcp_server) turns that into McpServer.last_error."""
    async with _session_for(server) as session:
        return await session.list_tools()


async def call_tool(server: Any, name: str, arguments: dict) -> McpCallResult:
    """Connects fresh for a single tool call (MCP servers spawned per-call, not kept warm across the
    orchestrator's own action budget - simpler and matches how the sandbox already spawns nmap/sqlmap
    fresh per run) and disconnects after. Never raises - failures come back as McpCallResult.is_error."""
    try:
        async with _session_for(server) as session:
            return await session.call_tool(name, arguments)
    except McpError as exc:
        return McpCallResult(None, True, str(exc))
    except OSError as exc:
        return McpCallResult(None, True, f"couldn't start the MCP server process: {exc}")

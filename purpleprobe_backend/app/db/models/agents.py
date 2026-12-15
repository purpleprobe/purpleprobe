"""Agents, LLM profiles, MCP servers, skills and tools - the "System" section of the Angular app.
Tool is a shared catalog (same tools for everyone); ToolRun records one execution against one task and
is what Tool.callsToday is computed from. Everything else here is org-scoped.
"""
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.models.mixins import IdMixin, OrgScopedMixin, TimestampMixin


class Agent(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "agents"

    key: Mapped[str] = mapped_column(String(40), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    kind: Mapped[str] = mapped_column(String(10), nullable=False, default="builtin")  # builtin|custom
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    mcp_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    skill_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    tool_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    state: Mapped[str] = mapped_column(String(10), nullable=False, default="idle")


class LlmProfile(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "llm_profiles"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    vendor: Mapped[str] = mapped_column(String(40), nullable=False)  # Anthropic|OpenAI|DeepSeek|Local
    model: Mapped[str] = mapped_column(String(160), nullable=False)
    base_url: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    # Encrypted with app.core.crypto.encrypt_secret; never serialised - see schemas.llm.LlmProfileOut.key_masked.
    encrypted_api_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    favorite: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rps: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rpm: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    context_window_k: Mapped[int] = mapped_column(Integer, nullable=False, default=128)
    thinking: Mapped[str] = mapped_column(String(10), nullable=False, default="off")  # off|low|medium|high


class McpServer(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """A Model Context Protocol server this org's planner can discover tools from and call (consumption
    only - PurpleProbe does not also expose itself as an MCP server, unlike ARTEX's mcp_server.go).
    command/args are for transport="stdio" (a local process this API spawns - command execution, hence
    admin-only in app/api/routers/mcp.py); url is for transport="http"."""

    __tablename__ = "mcp_servers"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    transport: Mapped[str] = mapped_column(String(10), nullable=False)  # stdio|http
    command: Mapped[str | None] = mapped_column(String(500), nullable=True)
    args: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    tool_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    connected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    tools: Mapped[list["McpTool"]] = relationship(back_populates="server", cascade="all, delete-orphan")


class McpTool(IdMixin, TimestampMixin, Base):
    """One tool discovered from an McpServer's tools/list response (app/engine/mcp/client.py), refreshed
    every time the operator reconnects that server. Fed into the planner's native tool-calling catalog
    alongside nmap/sqlmap/http_probe/nuclei (app/engine/orchestrator.py)."""

    __tablename__ = "mcp_tools"

    mcp_server_id: Mapped[str] = mapped_column(String(36), ForeignKey("mcp_servers.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    input_schema: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    server: Mapped["McpServer"] = relationship(back_populates="tools")


class Skill(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """A Markdown capability package. When enabled, its content is folded verbatim into the planner's
    system prompt for every task (app/engine/orchestrator.py) - scoped down from ARTEX's per-agent skill
    binding (skills/*.md + agent-specific tool_ids-style binding) to one org-wide on/off switch per skill."""

    __tablename__ = "skills"

    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    used_by: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Tool(IdMixin, TimestampMixin, Base):
    """Global catalog - not org-scoped. Seeded once; see app/db/seed.py."""

    __tablename__ = "tools"

    name: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    dangerous: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Maps to an executable the sandbox runner knows how to invoke (app/engine/tools/registry.py).
    # None for tools that aren't wired to real execution yet (see README, "What's stubbed for v1").
    runner: Mapped[str | None] = mapped_column(String(40), nullable=True)


class ToolRun(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    __tablename__ = "tool_runs"

    tool_id: Mapped[str] = mapped_column(String(36), ForeignKey("tools.id", ondelete="CASCADE"), nullable=False, index=True)
    task_id: Mapped[str] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="running")  # running|done|failed
    command: Mapped[str] = mapped_column(Text, nullable=False, default="")
    output: Mapped[str] = mapped_column(Text, nullable=False, default="")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    tool: Mapped["Tool"] = relationship()

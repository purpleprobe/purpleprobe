"""MCP (Model Context Protocol) connector management - registration is admin-only because transport=
"stdio" means specifying an arbitrary command this API will spawn as a subprocess (the same risk class
as app/api/routers/traffic.py's proxy start/stop). app/engine/mcp/client.py is the real wire-protocol
client (no `mcp` SDK - see its module docstring); app/engine/orchestrator.py feeds every connected
server's tools into the planner's native tool-calling loop.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, require_role
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.agents import McpServer, McpTool
from app.db.models.tenancy import Organization, User
from app.engine.mcp import client as mcp_client
from app.engine.mcp.client import McpError
from app.schemas.agents import McpServerIn, McpServerOut, McpToolOut
from app.services.mapping import mcp_server_out, mcp_tool_out

router = APIRouter(prefix="/mcp", tags=["mcp"])


@router.get("", response_model=list[McpServerOut])
async def list_mcp_servers(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[McpServerOut]:
    rows = (await db.execute(select(McpServer).where(McpServer.org_id == org.id))).scalars().all()
    return [mcp_server_out(s) for s in rows]


@router.post("", response_model=McpServerOut, status_code=201)
async def register_mcp_server(
    payload: McpServerIn, org: Organization = Depends(get_current_org),
    _user: User = Depends(require_role("admin")), db: AsyncSession = Depends(get_db),
) -> McpServerOut:
    if payload.transport == "stdio" and not payload.command:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "stdio servers need a command")
    if payload.transport == "http" and not payload.url:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "http servers need a url")
    server = McpServer(
        org_id=org.id, name=payload.name, transport=payload.transport, command=payload.command,
        args=payload.args, url=payload.url, tool_count=0, connected=False,
    )
    db.add(server)
    await db.commit()
    await db.refresh(server)
    return mcp_server_out(server)


@router.post("/{server_id}/connect", response_model=McpServerOut)
async def connect_mcp_server(
    server_id: str, org: Organization = Depends(get_current_org),
    _user: User = Depends(require_role("admin")), db: AsyncSession = Depends(get_db),
) -> McpServerOut:
    """Runs the real initialize handshake + tools/list against the server (app/engine/mcp/client.py) and
    replaces its McpTool rows with whatever came back. Any failure is recorded in last_error and
    surfaced as connected=false - never raises past that, same as the traffic proxy's status reporting."""
    server = await get_owned_or_404(db, McpServer, server_id, org.id)
    try:
        tools = await mcp_client.discover_tools(server)
    except McpError as exc:
        server.connected = False
        server.last_error = str(exc)[:2000]
        await db.commit()
        await db.refresh(server)
        return mcp_server_out(server)
    except OSError as exc:
        server.connected = False
        server.last_error = f"couldn't start the MCP server process: {exc}"[:2000]
        await db.commit()
        await db.refresh(server)
        return mcp_server_out(server)

    await db.execute(McpTool.__table__.delete().where(McpTool.mcp_server_id == server.id))
    for t in tools:
        db.add(McpTool(mcp_server_id=server.id, name=t.name, description=t.description, input_schema=t.input_schema))
    server.connected = True
    server.tool_count = len(tools)
    server.last_error = None
    await db.commit()
    await db.refresh(server)
    return mcp_server_out(server)


@router.get("/{server_id}/tools", response_model=list[McpToolOut])
async def list_mcp_tools(server_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[McpToolOut]:
    await get_owned_or_404(db, McpServer, server_id, org.id)
    rows = (await db.execute(select(McpTool).where(McpTool.mcp_server_id == server_id))).scalars().all()
    return [mcp_tool_out(t) for t in rows]


@router.delete("/{server_id}", status_code=204)
async def delete_mcp_server(
    server_id: str, org: Organization = Depends(get_current_org),
    _user: User = Depends(require_role("admin")), db: AsyncSession = Depends(get_db),
) -> None:
    server = await get_owned_or_404(db, McpServer, server_id, org.id)
    await db.delete(server)
    await db.commit()

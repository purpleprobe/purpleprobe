from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.db.base import get_db
from app.db.models.agents import McpServer
from app.db.models.tenancy import Organization
from app.schemas.agents import McpServerOut
from app.services.mapping import mcp_server_out

router = APIRouter(prefix="/mcp", tags=["mcp"])


@router.get("", response_model=list[McpServerOut])
async def list_mcp_servers(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[McpServerOut]:
    rows = (await db.execute(select(McpServer).where(McpServer.org_id == org.id))).scalars().all()
    return [mcp_server_out(s) for s in rows]

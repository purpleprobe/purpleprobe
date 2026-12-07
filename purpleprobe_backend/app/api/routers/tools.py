from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.db.base import get_db
from app.db.models.agents import Tool, ToolRun
from app.db.models.tenancy import Organization
from app.schemas.agents import ToolOut
from app.services.mapping import tool_out

router = APIRouter(prefix="/tools", tags=["tools"])


@router.get("", response_model=list[ToolOut])
async def list_tools(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[ToolOut]:
    tools = (await db.execute(select(Tool))).scalars().all()
    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    counts_stmt = (
        select(ToolRun.tool_id, func.count(ToolRun.id))
        .where(ToolRun.org_id == org.id, ToolRun.created_at >= today_start)
        .group_by(ToolRun.tool_id)
    )
    counts = dict((await db.execute(counts_stmt)).all())
    return [tool_out(t, calls_today=counts.get(t.id, 0)) for t in tools]

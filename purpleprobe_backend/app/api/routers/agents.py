from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.db.base import get_db
from app.db.models.agents import Agent
from app.db.models.tenancy import Organization
from app.schemas.agents import AgentOut
from app.services.mapping import agent_out

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("", response_model=list[AgentOut])
async def list_agents(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[AgentOut]:
    rows = (await db.execute(select(Agent).where(Agent.org_id == org.id))).scalars().all()
    return [agent_out(a) for a in rows]

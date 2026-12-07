from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.db.base import get_db
from app.db.models.tenancy import Organization
from app.db.models.traffic import TrafficEntry
from app.schemas.traffic import TrafficEntryCreate, TrafficEntryOut
from app.services.mapping import traffic_entry_out

router = APIRouter(prefix="/traffic", tags=["traffic"])


@router.get("", response_model=list[TrafficEntryOut])
async def list_traffic(
    task_id: str | None = None, method: str | None = None, limit: int = 200,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[TrafficEntryOut]:
    stmt = select(TrafficEntry).where(TrafficEntry.org_id == org.id)
    if task_id:
        stmt = stmt.where(TrafficEntry.task_id == task_id)
    if method and method != "all":
        stmt = stmt.where(TrafficEntry.method == method)
    stmt = stmt.order_by(TrafficEntry.created_at.desc()).limit(limit)
    rows = (await db.execute(stmt)).scalars().all()
    return [traffic_entry_out(r) for r in reversed(rows)]


@router.post("", response_model=TrafficEntryOut, status_code=201)
async def ingest_traffic(
    payload: TrafficEntryCreate, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> TrafficEntryOut:
    """Used by the optional mitmproxy addon (see core/config.py) or the engine itself when a worker
    agent makes an HTTP request as part of a task."""
    entry = TrafficEntry(org_id=org.id, **payload.model_dump())
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return traffic_entry_out(entry)

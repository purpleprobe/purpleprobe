from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.db.base import get_db
from app.db.models.tasks import DiscoverItem
from app.db.models.tenancy import Organization
from app.schemas.tasks import DiscoverItemOut
from app.services.mapping import discover_item_out

router = APIRouter(prefix="/discover", tags=["discover"])


@router.get("", response_model=list[DiscoverItemOut])
async def list_discover_items(
    task_id: str | None = None, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[DiscoverItemOut]:
    stmt = select(DiscoverItem).where(DiscoverItem.org_id == org.id)
    if task_id:
        stmt = stmt.where(DiscoverItem.task_id == task_id)
    rows = (await db.execute(stmt.order_by(DiscoverItem.created_at.desc()))).scalars().all()
    return [discover_item_out(r) for r in rows]

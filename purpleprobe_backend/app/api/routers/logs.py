from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.db.base import get_db
from app.db.models.guardrails import LogEntry
from app.db.models.tenancy import Organization
from app.schemas.guardrails import LogEntryOut
from app.services.mapping import log_entry_out

router = APIRouter(prefix="/logs", tags=["logs"])


@router.get("", response_model=list[LogEntryOut])
async def list_logs(
    level: str | None = None, search: str | None = None, limit: int = 200,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[LogEntryOut]:
    stmt = select(LogEntry).where(LogEntry.org_id == org.id)
    if level and level != "all":
        stmt = stmt.where(LogEntry.level == level)
    if search:
        stmt = stmt.where(LogEntry.message.ilike(f"%{search}%"))
    rows = (await db.execute(stmt.order_by(LogEntry.created_at.desc()).limit(limit))).scalars().all()
    return [log_entry_out(r) for r in reversed(rows)]

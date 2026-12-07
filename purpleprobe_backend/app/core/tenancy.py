"""The one place that's supposed to make "forgot to filter by org_id" hard to do. Every router that
fetches a single row by id should go through get_owned_or_404 instead of session.get(Model, id) - the
latter would happily return another tenant's row if the id is guessed/enumerated.
"""
from typing import TypeVar

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


async def get_owned_or_404(db: AsyncSession, model: type[ModelT], row_id: str, org_id: str) -> ModelT:
    stmt = select(model).where(model.id == row_id, model.org_id == org_id)  # type: ignore[attr-defined]
    row = (await db.execute(stmt)).scalar_one_or_none()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return row

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, require_role
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.guardrails import InterceptRule
from app.db.models.tenancy import Organization
from app.schemas.guardrails import InterceptRuleIn, InterceptRuleOut
from app.services.mapping import intercept_rule_out

router = APIRouter(prefix="/intercept-rules", tags=["intercept"])


@router.get("", response_model=list[InterceptRuleOut])
async def list_rules(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[InterceptRuleOut]:
    rows = (await db.execute(select(InterceptRule).where(InterceptRule.org_id == org.id).order_by(InterceptRule.priority))).scalars().all()
    return [intercept_rule_out(r) for r in rows]


@router.post("", response_model=InterceptRuleOut, status_code=201, dependencies=[Depends(require_role("admin"))])
async def create_rule(payload: InterceptRuleIn, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> InterceptRuleOut:
    rule = InterceptRule(org_id=org.id, **payload.model_dump())
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return intercept_rule_out(rule)


@router.post("/{rule_id}/toggle", response_model=InterceptRuleOut)
async def toggle_rule(rule_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> InterceptRuleOut:
    rule = await get_owned_or_404(db, InterceptRule, rule_id, org.id)
    rule.enabled = not rule.enabled
    await db.commit()
    await db.refresh(rule)
    return intercept_rule_out(rule)


@router.delete("/{rule_id}", status_code=204, dependencies=[Depends(require_role("admin"))])
async def delete_rule(rule_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> None:
    rule = await get_owned_or_404(db, InterceptRule, rule_id, org.id)
    await db.delete(rule)
    await db.commit()

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.agents import Skill
from app.db.models.tenancy import Organization
from app.schemas.agents import SkillOut
from app.services.mapping import skill_out

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=list[SkillOut])
async def list_skills(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[SkillOut]:
    rows = (await db.execute(select(Skill).where(Skill.org_id == org.id))).scalars().all()
    return [skill_out(s) for s in rows]


@router.post("/{skill_id}/toggle", response_model=list[SkillOut])
async def toggle_skill(skill_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[SkillOut]:
    skill = await get_owned_or_404(db, Skill, skill_id, org.id)
    skill.enabled = not skill.enabled
    await db.commit()
    rows = (await db.execute(select(Skill).where(Skill.org_id == org.id))).scalars().all()
    return [skill_out(s) for s in rows]

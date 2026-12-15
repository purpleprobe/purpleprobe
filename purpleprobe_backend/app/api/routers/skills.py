from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.agents import Skill
from app.db.models.tenancy import Organization
from app.schemas.agents import SkillIn, SkillOut, SkillUpdate
from app.services.mapping import skill_out

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("", response_model=list[SkillOut])
async def list_skills(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[SkillOut]:
    rows = (await db.execute(select(Skill).where(Skill.org_id == org.id))).scalars().all()
    return [skill_out(s) for s in rows]


@router.post("", response_model=SkillOut, status_code=201)
async def create_skill(payload: SkillIn, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> SkillOut:
    skill = Skill(org_id=org.id, name=payload.name, description=payload.description, content=payload.content, enabled=True, used_by=0)
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return skill_out(skill)


@router.patch("/{skill_id}", response_model=SkillOut)
async def update_skill(skill_id: str, payload: SkillUpdate, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> SkillOut:
    skill = await get_owned_or_404(db, Skill, skill_id, org.id)
    if payload.name is not None:
        skill.name = payload.name
    if payload.description is not None:
        skill.description = payload.description
    if payload.content is not None:
        skill.content = payload.content
    await db.commit()
    await db.refresh(skill)
    return skill_out(skill)


@router.delete("/{skill_id}", status_code=204)
async def delete_skill(skill_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> None:
    skill = await get_owned_or_404(db, Skill, skill_id, org.id)
    await db.delete(skill)
    await db.commit()


@router.post("/{skill_id}/toggle", response_model=list[SkillOut])
async def toggle_skill(skill_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[SkillOut]:
    skill = await get_owned_or_404(db, Skill, skill_id, org.id)
    skill.enabled = not skill.enabled
    await db.commit()
    rows = (await db.execute(select(Skill).where(Skill.org_id == org.id))).scalars().all()
    return [skill_out(s) for s in rows]

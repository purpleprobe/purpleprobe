from fastapi import APIRouter, Depends
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org, require_role
from app.core.crypto import encrypt_secret
from app.core.tenancy import get_owned_or_404
from app.db.base import get_db
from app.db.models.agents import LlmProfile
from app.db.models.tenancy import Organization
from app.schemas.agents import LlmProfileIn, LlmProfileOut
from app.services.mapping import llm_profile_out

router = APIRouter(prefix="/llm", tags=["llm"])


@router.get("", response_model=list[LlmProfileOut])
async def list_profiles(org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db)) -> list[LlmProfileOut]:
    rows = (await db.execute(select(LlmProfile).where(LlmProfile.org_id == org.id))).scalars().all()
    return [llm_profile_out(p) for p in rows]


@router.post("", response_model=LlmProfileOut, status_code=201, dependencies=[Depends(require_role("admin"))])
async def create_profile(
    payload: LlmProfileIn, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> LlmProfileOut:
    profile = LlmProfile(
        org_id=org.id, name=payload.name, vendor=payload.vendor, model=payload.model,
        base_url=payload.base_url, rps=payload.rps, rpm=payload.rpm,
        context_window_k=payload.context_window_k, thinking=payload.thinking,
        encrypted_api_key=encrypt_secret(payload.api_key) if payload.api_key else None,
    )
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return llm_profile_out(profile)


@router.patch("/{profile_id}", response_model=LlmProfileOut, dependencies=[Depends(require_role("admin"))])
async def update_profile(
    profile_id: str, payload: LlmProfileIn, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> LlmProfileOut:
    profile = await get_owned_or_404(db, LlmProfile, profile_id, org.id)
    profile.name, profile.vendor, profile.model = payload.name, payload.vendor, payload.model
    profile.base_url = payload.base_url
    profile.rps, profile.rpm = payload.rps, payload.rpm
    profile.context_window_k, profile.thinking = payload.context_window_k, payload.thinking
    if payload.api_key:
        profile.encrypted_api_key = encrypt_secret(payload.api_key)
    await db.commit()
    await db.refresh(profile)
    return llm_profile_out(profile)


@router.post("/{profile_id}/activate", response_model=list[LlmProfileOut])
async def activate_profile(
    profile_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[LlmProfileOut]:
    await get_owned_or_404(db, LlmProfile, profile_id, org.id)
    await db.execute(update(LlmProfile).where(LlmProfile.org_id == org.id).values(active=False))
    await db.execute(update(LlmProfile).where(LlmProfile.id == profile_id).values(active=True))
    await db.commit()
    rows = (await db.execute(select(LlmProfile).where(LlmProfile.org_id == org.id))).scalars().all()
    return [llm_profile_out(p) for p in rows]

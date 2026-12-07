import asyncio

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import AsyncSessionLocal, get_db
from app.db.models.chat import Conversation, Message
from app.db.models.tenancy import Organization
from app.schemas.chat import ChatConversationOut, ChatMessageCreate, ChatMessageOut
from app.services.mapping import chat_conversation_out, chat_message_out

router = APIRouter(tags=["chat"])


async def _last_message_and_time(db: AsyncSession, conversation_id: str):
    stmt = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc())
        .limit(1)
    )
    last = (await db.execute(stmt)).scalar_one_or_none()
    if last is None:
        return "", None
    return last.content, last.created_at


@router.get("/conversations", response_model=list[ChatConversationOut])
async def list_conversations(
    task_id: str | None = None, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[ChatConversationOut]:
    stmt = select(Conversation).where(Conversation.org_id == org.id)
    if task_id:
        stmt = stmt.where(Conversation.task_id == task_id)
    conversations = (await db.execute(stmt)).scalars().all()
    out = []
    for conv in conversations:
        last_message, last_time = await _last_message_and_time(db, conv.id)
        out.append(chat_conversation_out(conv, last_message=last_message, last_time=last_time or conv.created_at))
    out.sort(key=lambda c: c.last_time, reverse=True)
    return out


@router.get("/conversations/{conversation_id}/messages", response_model=list[ChatMessageOut])
async def list_messages(
    conversation_id: str, org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[ChatMessageOut]:
    await get_owned_or_404(db, Conversation, conversation_id, org.id)
    stmt = select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.asc())
    rows = (await db.execute(stmt)).scalars().all()
    return [chat_message_out(m) for m in rows]


async def _write_agent_reply(conversation_id: str) -> None:
    """Runs after the response is already sent (FastAPI BackgroundTasks) - a stand-in for the real
    agent loop until app/engine/orchestrator.py drives this conversation for real (see its docstring)."""
    await asyncio.sleep(1.2)
    async with AsyncSessionLocal() as db:
        conv = await db.get(Conversation, conversation_id)
        if conv is None:
            return
        db.add(
            Message(
                conversation_id=conversation_id, role="agent",
                content="Noted - I'll fold that into the next planning round and report back here once there's a result.",
            )
        )
        await db.commit()


@router.post("/conversations/{conversation_id}/messages", response_model=list[ChatMessageOut], status_code=201)
async def send_message(
    conversation_id: str, payload: ChatMessageCreate, background: BackgroundTasks,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[ChatMessageOut]:
    await get_owned_or_404(db, Conversation, conversation_id, org.id)
    db.add(Message(conversation_id=conversation_id, role="operator", content=payload.content))
    await db.commit()
    background.add_task(_write_agent_reply, conversation_id)
    stmt = select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.asc())
    rows = (await db.execute(stmt)).scalars().all()
    return [chat_message_out(m) for m in rows]

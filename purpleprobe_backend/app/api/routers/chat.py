from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_org
from app.core.tenancy import get_owned_or_404
from app.db.base import AsyncSessionLocal, get_db
from app.db.models.chat import Conversation, Message
from app.db.models.tasks import Task
from app.db.models.tenancy import Organization
from app.engine.llm.client import generate_reply, resolve_profile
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


CHAT_SYSTEM_PROMPT = (
    "You are {agent_name}, an agent in PurpleProbe, an authorized penetration-testing platform, talking to "
    "the human operator. Be concise and concrete. Operator goal for this task: {goal}. Target: {target}. "
    "Only state facts from the conversation; never invent scan results. You cannot run tools from this chat - "
    "if the operator asks for new work, say what you would do next and that it needs a new task or approval."
)


async def _write_agent_reply(conversation_id: str, org_id: str) -> None:
    """Runs after the response is already sent (FastAPI BackgroundTasks). Replies with the task's LLM
    profile (or the org's active one); falls back to an explicit notice when none works."""
    async with AsyncSessionLocal() as db:
        conv = await db.get(Conversation, conversation_id)
        if conv is None:
            return
        task = await db.get(Task, conv.task_id) if conv.task_id else None
        history = (
            await db.execute(
                select(Message).where(Message.conversation_id == conversation_id)
                .order_by(Message.created_at.desc()).limit(12)
            )
        ).scalars().all()
        transcript = "\n".join(f"{m.role}: {m.content[:1500]}" for m in reversed(history))

        profile = await resolve_profile(db, org_id, task.llm_profile_id if task else None)
        if profile is None:
            reply = "No LLM profile with an API key is configured, so I can't reason about this yet. Add one under System > LLM."
        else:
            result = await generate_reply(
                profile,
                system_prompt=CHAT_SYSTEM_PROMPT.format(
                    agent_name=conv.agent_name, goal=task.goal if task else "n/a", target=task.target if task else "n/a",
                ),
                user_message=f"Conversation so far:\n{transcript}\n\nReply to the operator's latest message.",
            )
            if result.text is None:
                reply = f"I couldn't reach the LLM ({result.error})."
            else:
                reply = result.text
                conv.tokens_in += result.tokens_in
                conv.tokens_out += result.tokens_out
                conv.tokens_cache += result.tokens_cache
                if task is not None:
                    task.tokens_in += result.tokens_in
                    task.tokens_out += result.tokens_out
                    task.tokens_cache += result.tokens_cache
        db.add(Message(conversation_id=conversation_id, role="agent", content=reply))
        await db.commit()


@router.post("/conversations/{conversation_id}/messages", response_model=list[ChatMessageOut], status_code=201)
async def send_message(
    conversation_id: str, payload: ChatMessageCreate, background: BackgroundTasks,
    org: Organization = Depends(get_current_org), db: AsyncSession = Depends(get_db),
) -> list[ChatMessageOut]:
    await get_owned_or_404(db, Conversation, conversation_id, org.id)
    db.add(Message(conversation_id=conversation_id, role="operator", content=payload.content))
    await db.commit()
    background.add_task(_write_agent_reply, conversation_id, org.id)
    stmt = select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.asc())
    rows = (await db.execute(stmt)).scalars().all()
    return [chat_message_out(m) for m in rows]

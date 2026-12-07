from datetime import datetime

from app.schemas.common import CamelModel


class ChatConversationOut(CamelModel):
    id: str
    task_id: str | None
    agent_key: str
    agent_name: str
    title: str
    last_message: str
    last_time: datetime
    tokens_in: int
    tokens_out: int
    tokens_cache: int
    group: str
    state: str


class ChatMessageOut(CamelModel):
    id: str
    conversation_id: str
    role: str
    tool_name: str | None = None
    content: str
    time: datetime


class ChatMessageCreate(CamelModel):
    content: str

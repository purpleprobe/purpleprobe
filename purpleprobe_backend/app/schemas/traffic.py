from datetime import datetime

from app.schemas.common import CamelModel


class TrafficEntryOut(CamelModel):
    id: str
    time: datetime
    host: str
    method: str
    url: str
    status: int
    content_type: str
    size_bytes: int
    flagged: bool


class TrafficEntryCreate(CamelModel):
    """For the optional mitmproxy addon to post captured exchanges - see core/config.py."""

    task_id: str | None = None
    host: str
    method: str
    url: str
    status: int
    content_type: str = ""
    size_bytes: int = 0
    flagged: bool = False

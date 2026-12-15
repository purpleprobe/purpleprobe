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
    duration_ms: int | None = None


class TrafficEntryDetailOut(TrafficEntryOut):
    """Full exchange detail, including headers/bodies - kept separate from the list response so listing
    a page of traffic never has to pull every body over the wire."""

    request_headers: dict = {}
    request_body: str | None = None
    request_body_truncated: bool = False
    response_headers: dict = {}
    response_body: str | None = None
    response_body_truncated: bool = False


class TrafficEntryCreate(CamelModel):
    """Posted by the real mitmproxy addon (app/engine/traffic/mitm_addon.py) or, in principle, any other
    future capture source - see app/engine/traffic/manager.py for how the addon process is started."""

    task_id: str | None = None
    host: str
    method: str
    url: str
    status: int
    content_type: str = ""
    size_bytes: int = 0
    flagged: bool = False
    request_headers: dict = {}
    request_body: str | None = None
    request_body_truncated: bool = False
    response_headers: dict = {}
    response_body: str | None = None
    response_body_truncated: bool = False
    duration_ms: int | None = None


class TrafficCheckIn(CamelModel):
    """The mitmproxy addon's real-time pre-forward guard check - see POST /traffic/check."""

    stage: str  # input|output
    text: str


class TrafficCheckOut(CamelModel):
    policy: str  # allow|ask|deny
    rule_name: str | None = None


class ProxyStatusOut(CamelModel):
    running: bool
    port: int | None = None
    pid: int | None = None
    ca_cert_available: bool = False

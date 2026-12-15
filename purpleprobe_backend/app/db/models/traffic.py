from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models.mixins import IdMixin, OrgScopedMixin, TimestampMixin


class TrafficEntry(IdMixin, OrgScopedMixin, TimestampMixin, Base):
    """One HTTP(S) exchange - either posted by the real mitmproxy addon (app/engine/traffic/mitm_addon.py,
    started/stopped via app/engine/traffic/manager.py) or by the engine itself. Headers/bodies are what
    Phase 4 added: the addon captures the real exchange, not just its metadata - bodies are truncated and
    binary bodies replaced with a short tag rather than stored raw (app/engine/traffic/bodies.py)."""

    __tablename__ = "traffic_entries"

    task_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=True, index=True)
    host: Mapped[str] = mapped_column(String(255), nullable=False)
    method: Mapped[str] = mapped_column(String(10), nullable=False)
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False)
    content_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    flagged: Mapped[bool] = mapped_column(default=False, nullable=False)
    request_headers: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    request_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_body_truncated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    response_headers: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    response_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    response_body_truncated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)

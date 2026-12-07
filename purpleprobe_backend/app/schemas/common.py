"""Shared Pydantic config: every schema serialises as camelCase (taskId, lastActivityAt, ...) so the
response bodies are a drop-in match for the TypeScript interfaces in purpleprobe_angular/src/app/core/models.ts.
FastAPI defaults response_model_by_alias=True, so this "just works" without per-route config.
"""
from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class Page(CamelModel):
    """Generic paginated list envelope, used where a collection can grow large (traffic, logs)."""

    data: list
    total: int

"""Application settings, loaded from environment variables (.env in dev, real env vars in prod).

Note on scope: mitmproxy isn't wired as a running process in this v1 - the `traffic_entries` table and
API exist so a small mitmproxy addon script (posting captured exchanges to POST /api/traffic) can feed it
later. Spelled out in README under "What's stubbed for v1".
"""
from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PurpleProbe API"
    environment: Literal["development", "production", "test"] = "development"
    debug: bool = True

    # Postgres is the documented/production database (matches ARTEX's own choice: JSONB for flexible
    # finding/graph data). SQLite is accepted too (sqlite+aiosqlite:///./dev.db) for local dev without
    # Docker/Postgres installed - every model avoids Postgres-only column types so both work.
    database_url: str = "sqlite+aiosqlite:///./dev.db"

    # JWT
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12
    refresh_token_expire_days: int = 30

    # CORS - the Angular dev server and the production frontend origin.
    cors_origins: list[str] = ["http://localhost:4200", "http://localhost:4300"]

    # Redis / arq background queue. If unreachable, the API falls back to running engine ticks
    # in-process via FastAPI BackgroundTasks so local dev works without Redis.
    redis_url: str = "redis://localhost:6379/0"
    use_background_queue: bool = True

    # Stripe billing
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_starter: str = ""
    stripe_price_team: str = ""
    billing_enabled: bool = False

    # LLM providers (used by the engine's worker/planner agents)
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    llm_default_model: str = "claude-opus-4-8"

    # Tool execution sandboxing (container-per-task). If Docker is unreachable the engine marks the
    # tool run as failed instead of crashing, so the API keeps working for everything else.
    docker_host: str = ""  # empty = use the local Docker daemon's default (DOCKER_HOST env / unix socket)
    sandbox_image: str = "purpleprobe-toolbox:latest"
    sandbox_network: str = "none"  # per-run network is attached explicitly by the sandbox, see engine/tools/sandbox.py
    sandbox_timeout_seconds: int = 300

    frontend_url: str = "http://localhost:4200"


@lru_cache
def get_settings() -> Settings:
    return Settings()

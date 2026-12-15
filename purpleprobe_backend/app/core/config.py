"""Application settings, loaded from environment variables (.env in dev, real env vars in prod).

Note on scope: mitmproxy isn't wired as a running process in this v1 - the `traffic_entries` table and
API exist so a small mitmproxy addon script (posting captured exchanges to POST /api/traffic) can feed it
later. Spelled out in README under "What's stubbed for v1".
"""
from functools import lru_cache
from pathlib import Path
from typing import Literal
import warnings

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve .env next to the backend package so it loads no matter which directory the server is started from.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"

PLACEHOLDER_PREFIXES = ("GENERATE_", "CHANGE_THIS")

SETUP_HINT = (
    "Run `python setup.py` from the repository root to generate all secrets automatically, "
    "or copy .env.example to .env and fill them in by hand."
)


# Known insecure secrets that should never be used in production
INSECURE_SECRETS = {
    "dev-secret-change-me",
    "dev-secret-for-local-testing-only",
    "change-me-to-a-long-random-string",
    "secret",
    "password",
    "test",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8", extra="ignore")

    app_name: str = "PurpleProbe API"
    environment: Literal["development", "production", "test"] = "development"
    debug: bool = False  # FIXED: Secure default

    # Postgres is the documented/production database (matches ARTEX's own choice: JSONB for flexible
    # finding/graph data). SQLite is accepted too (sqlite+aiosqlite:///./dev.db) for local dev without
    # Docker/Postgres installed - every model avoids Postgres-only column types so both work.
    database_url: str = "sqlite+aiosqlite:///./dev.db"

    # JWT - SECURITY: Must be a strong, random secret (min 32 characters)
    # Generate with: python -c "import secrets; print(secrets.token_urlsafe(32))"
    jwt_secret: str = Field(default="dev-secret-change-me", min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12
    refresh_token_expire_days: int = 30

    # Encryption key for storing sensitive data (LLM API keys, etc.)
    # SECURITY: Must be separate from JWT secret to allow independent rotation
    # Generate with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    encryption_key: str = Field(default="", min_length=0)  # Will be validated in model_validator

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
    # sandbox_mode="local" is an opt-in dev fallback that runs the tool binaries (nmap, sqlmap) directly
    # on the host via subprocess if they're on PATH - no container isolation, see engine/tools/sandbox.py.
    sandbox_mode: Literal["docker", "local"] = "docker"
    docker_host: str = ""  # empty = use the local Docker daemon's default (DOCKER_HOST env / unix socket)
    sandbox_image: str = "purpleprobe-toolbox:latest"
    sandbox_network: str = "none"  # per-run network is attached explicitly by the sandbox, see engine/tools/sandbox.py
    sandbox_timeout_seconds: int = 300

    # Live traffic capture (Phase 4, app/engine/traffic/manager.py): mitmproxy runs in its own venv,
    # never the API's - mitmproxy's dependency set has broken this app's bcrypt/cryptography versions
    # before (bcrypt 5.x vs. passlib). mitm_venv_dir defaults to "<backend>/.venv-mitm" (`python -m venv
    # .venv-mitm && .venv-mitm/Scripts/pip install mitmproxy`).
    mitm_venv_dir: str = ""
    mitm_confdir: str = ""  # empty = ~/.purpleprobe/mitm/<org_id> (CA cert + mitmproxy state per org)
    # Base URL the mitmproxy addon process posts captured exchanges back to - must be reachable from
    # wherever mitmdump runs (same host in dev; the API's own public URL/service name in Docker).
    public_api_base_url: str = "http://127.0.0.1:8787/api"

    frontend_url: str = "http://localhost:4200"

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, v: str, info) -> str:
        """Validate JWT secret strength and warn about insecure defaults."""
        # Allow insecure secrets in development/test, but warn
        if v in INSECURE_SECRETS or v.startswith(PLACEHOLDER_PREFIXES):
            env = info.data.get("environment", "development")
            if env == "production":
                raise ValueError(
                    f"Production environment requires a secure JWT_SECRET. "
                    f"Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(32))\""
                )
            warnings.warn(
                f"Using insecure JWT_SECRET '{v}'. This is only acceptable in development. "
                f"Generate a secure secret with: python -c \"import secrets; print(secrets.token_urlsafe(32))\"",
                UserWarning
            )
        elif len(v) < 32:
            warnings.warn(
                f"JWT_SECRET is shorter than recommended (32+ characters). Current length: {len(v)}",
                UserWarning
            )
        return v

    @model_validator(mode="after")
    def validate_security_config(self) -> "Settings":
        """Validate overall security configuration."""
        # Encryption key: derive from JWT secret if not provided (backward compatibility)
        # but warn about it
        if not self.encryption_key:
            if self.environment == "production":
                raise ValueError(
                    "Production environment requires a separate ENCRYPTION_KEY. "
                    "Generate one with: python -c \"from cryptography.fernet import Fernet; "
                    "print(Fernet.generate_key().decode())\""
                )
            warnings.warn(
                "ENCRYPTION_KEY not set. Will derive from JWT_SECRET (not recommended). "
                "Set a separate ENCRYPTION_KEY for better security.",
                UserWarning
            )
            # Derive from JWT secret for backward compatibility
            import hashlib
            import base64
            digest = hashlib.sha256(self.jwt_secret.encode("utf-8")).digest()
            self.encryption_key = base64.urlsafe_b64encode(digest).decode("utf-8")

        if self.encryption_key.startswith(PLACEHOLDER_PREFIXES):
            raise ValueError(
                "ENCRYPTION_KEY is still the placeholder from .env.example. " + SETUP_HINT
            )

        # Validate encryption key is valid Fernet key format
        try:
            from cryptography.fernet import Fernet
            # Try to create a Fernet instance to validate the key
            Fernet(self.encryption_key.encode("utf-8"))
        except Exception as e:
            raise ValueError(
                f"Invalid ENCRYPTION_KEY format. Must be a valid Fernet key. "
                f"Generate one with: python -c \"from cryptography.fernet import Fernet; "
                f"print(Fernet.generate_key().decode())\". Error: {e}. {SETUP_HINT}"
            )

        # Warn if using SQLite in production
        if self.environment == "production" and self.database_url.startswith("sqlite"):
            warnings.warn(
                "Using SQLite in production is not recommended. Use PostgreSQL for production deployments.",
                UserWarning
            )

        # Local tool execution has no container isolation - acceptable for dev only.
        if self.environment == "production" and self.sandbox_mode == "local":
            warnings.warn(
                "SANDBOX_MODE=local runs pentesting tools directly on the host with no container "
                "isolation. Use the Docker sandbox in production.",
                UserWarning
            )

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

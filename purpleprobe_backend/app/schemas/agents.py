from pydantic import field_validator

from app.schemas.common import CamelModel


class AgentOut(CamelModel):
    id: str
    key: str
    name: str
    kind: str
    description: str
    mcp_count: int
    skill_count: int
    tool_count: int
    state: str


class LlmProfileIn(CamelModel):
    name: str
    vendor: str
    model: str
    base_url: str = ""
    api_key: str | None = None  # plaintext in, never out - see LlmProfileOut.key_masked
    rps: int = 0
    rpm: int = 0
    context_window_k: int = 128
    thinking: str = "off"


class LlmProfileOut(CamelModel):
    id: str
    name: str
    vendor: str
    model: str
    base_url: str
    key_masked: str
    active: bool
    favorite: bool
    rps: int
    rpm: int
    context_window_k: int
    thinking: str


class McpServerIn(CamelModel):
    name: str
    transport: str  # stdio|http
    command: str | None = None
    args: list[str] = []
    url: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v.strip() or len(v) > 160:
            raise ValueError("Name must be between 1 and 160 characters")
        return v.strip()

    @field_validator("transport")
    @classmethod
    def validate_transport(cls, v: str) -> str:
        if v not in ("stdio", "http"):
            raise ValueError("Transport must be 'stdio' or 'http'")
        return v


class McpServerOut(CamelModel):
    id: str
    name: str
    transport: str
    command: str | None = None
    args: list[str] = []
    url: str | None = None
    tool_count: int
    connected: bool
    last_error: str | None = None


class McpToolOut(CamelModel):
    id: str
    name: str
    description: str


class SkillIn(CamelModel):
    name: str
    description: str = ""
    content: str = ""

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v.strip() or len(v) > 160:
            raise ValueError("Name must be between 1 and 160 characters")
        return v.strip()


class SkillUpdate(CamelModel):
    name: str | None = None
    description: str | None = None
    content: str | None = None


class SkillOut(CamelModel):
    id: str
    name: str
    description: str
    content: str
    enabled: bool
    used_by: int


class ToolOut(CamelModel):
    id: str
    name: str
    category: str
    description: str
    dangerous: bool
    calls_today: int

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


class McpServerOut(CamelModel):
    id: str
    name: str
    transport: str
    tool_count: int
    connected: bool


class SkillOut(CamelModel):
    id: str
    name: str
    description: str
    enabled: bool
    used_by: int


class ToolOut(CamelModel):
    id: str
    name: str
    category: str
    description: str
    dangerous: bool
    calls_today: int

"""Import every model module so Base.metadata is fully populated for Alembic autogenerate and
Base.metadata.create_all() (used by tests / the SQLite dev fallback)."""
from app.db.models.agents import Agent, LlmProfile, McpServer, Skill, Tool, ToolRun  # noqa: F401
from app.db.models.billing import Plan, Subscription  # noqa: F401
from app.db.models.chat import Conversation, Message  # noqa: F401
from app.db.models.guardrails import Approval, InterceptRule, LogEntry  # noqa: F401
from app.db.models.targets import Asset, Company, ScopeRule  # noqa: F401
from app.db.models.tasks import DiscoverItem, Finding, FindingCase, FindingRetest, Goal, Task  # noqa: F401
from app.db.models.tenancy import Invite, Organization, User  # noqa: F401
from app.db.models.traffic import TrafficEntry  # noqa: F401

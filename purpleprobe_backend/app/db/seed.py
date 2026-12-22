"""Seed data. Tools are a global catalog seeded once at startup (same tools for every tenant); Agents and
a starter Intercept rule set are seeded per-organization right after signup, matching the shape the
Angular System pages expect from day one instead of showing empty screens.
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models.agents import Agent, Tool
from app.db.models.billing import Plan
from app.db.models.guardrails import InterceptRule

GLOBAL_TOOLS: list[dict] = [
    {"name": "nmap", "category": "Recon", "description": "Port and service discovery.", "dangerous": False, "runner": "nmap"},
    {"name": "sqlmap", "category": "Web", "description": "Automated SQL injection detection and exploitation.", "dangerous": True, "runner": "sqlmap"},
    {"name": "http_probe", "category": "Recon", "description": "Single HTTP GET to inspect status/headers for common web misconfigurations.", "dangerous": False, "runner": "http_probe"},
    {"name": "nuclei", "category": "Web", "description": "Template-based vulnerability scanner (CVEs, misconfigurations, exposed panels, default credentials).", "dangerous": False, "runner": "nuclei"},
    {"name": "httpx", "category": "Recon", "description": "HTTP probing and fingerprinting: status, title, web server, technologies, redirects, CDN.", "dangerous": False, "runner": "httpx"},
    {"name": "subfinder", "category": "Recon", "description": "Passive subdomain enumeration from public sources (no traffic sent to the target).", "dangerous": False, "runner": "subfinder"},
    {"name": "katana", "category": "Recon", "description": "Shallow same-host web crawler that maps pages, forms, scripts and parameterised endpoints.", "dangerous": False, "runner": "katana"},
    {"name": "mcp", "category": "Connectors", "description": "Calls a tool discovered from a connected MCP server (System > Connectors).", "dangerous": False, "runner": "mcp"},
    {"name": "nikto", "category": "Web", "description": "Web server misconfiguration scanner.", "dangerous": False, "runner": None},
    {"name": "hydra", "category": "Credentials", "description": "Online password guessing against login forms and services.", "dangerous": True, "runner": None},
    {"name": "curl", "category": "Network", "description": "Raw HTTP requests for manual probing.", "dangerous": False, "runner": None},
    {"name": "metasploit", "category": "Exploitation", "description": "Exploit framework for confirmed, known vulnerabilities.", "dangerous": True, "runner": None},
    {"name": "gobuster", "category": "Recon", "description": "Directory and subdomain brute forcing.", "dangerous": False, "runner": None},
]

DEFAULT_AGENTS: list[dict] = [
    {"key": "goals", "name": "Goal Planner", "kind": "builtin", "description": "Breaks a task goal into explorable sub-goals.", "tool_ids": []},
    {"key": "planner", "name": "Planner", "kind": "builtin", "description": "Reads the explore path, checks whether the goal is met, and writes intents.", "tool_ids": []},
    {"key": "mainagent", "name": "Main Agent", "kind": "builtin", "description": "Human-in-the-loop conversation; injects hints and high-priority intents.", "tool_ids": []},
    {"key": "worker", "name": "Worker Agent", "kind": "builtin", "description": "Claims an intent, runs the toolset, and writes findings back.", "tool_ids": []},
]

DEFAULT_RULES: list[dict] = [
    {"name": "Destructive commands need approval", "target": "command", "match_type": "regex", "pattern": r"rm\s+-rf|mkfs|dd\s+if=", "policy": "ask", "priority": 10},
    {"name": "Outbound exfil strings blocked", "target": "output", "match_type": "string", "pattern": "exfil", "policy": "deny", "priority": 20},
    {"name": "Cloud metadata endpoint blocked", "target": "output", "match_type": "string", "pattern": "169.254.169.254", "policy": "deny", "priority": 30},
]


DEFAULT_PLANS: list[dict] = [
    {"key": "starter", "name": "Starter", "price_cents": 4900, "interval": "month", "max_concurrent_tasks": 1, "max_companies": 1},
    {"key": "team", "name": "Team", "price_cents": 19900, "interval": "month", "max_concurrent_tasks": 5, "max_companies": 5},
]


async def seed_global_tools(db: AsyncSession) -> None:
    existing = (await db.execute(select(Tool.name))).scalars().all()
    for spec in GLOBAL_TOOLS:
        if spec["name"] not in existing:
            db.add(Tool(**spec))
    existing_plans = (await db.execute(select(Plan.key))).scalars().all()
    for spec in DEFAULT_PLANS:
        if spec["key"] not in existing_plans:
            db.add(Plan(**spec))
    await db.commit()


async def seed_new_org_defaults(db: AsyncSession, org_id: str) -> None:
    for spec in DEFAULT_AGENTS:
        db.add(Agent(org_id=org_id, **spec, mcp_ids=[], skill_ids=[]))
    for spec in DEFAULT_RULES:
        db.add(InterceptRule(org_id=org_id, enabled=True, **spec))
    await db.commit()

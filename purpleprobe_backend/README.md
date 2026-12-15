# PurpleProbe backend

Multi-tenant API for the PurpleProbe control room (purpleprobe_angular). A business signs up, gets its
own Organization, and sees only its own companies/tasks/findings/traffic/agents/etc. - every table is
scoped by `org_id` and every query goes through it (see "Multi-tenancy" below).

**Provenance and license:** this backend is a Python/FastAPI port of the pentesting engine from
[ARTEX](https://github.com/Autumn-27/ARTEX) / [artex-global](https://github.com/jiwoochris/artex-global)
(Go; goal/intent/finding pipeline, guard rules, traffic capture), so it is a derivative work and is released
under **AGPL-3.0**, the same license as upstream. See `../LICENSE` and `../NOTICE`. If you run a modified
version as a network service, AGPL §13 requires you to offer its users the corresponding source.

## What's real vs simulated in this v1

- **Real:** multi-tenant auth/orgs, scope/target management, tasks/findings/chat/approvals/logs data
  model and APIs, the guard/intercept pipeline (every tool command is checked against the org's rules
  before it runs), Stripe billing (checkout + webhook), and - when Docker is reachable - actual `nmap` and
  `sqlmap` execution in a sandboxed container per run (see `app/engine/tools/sandbox.py`), plus an
  in-process `http_probe` HTTP GET (`app/engine/tools/http_probe.py`) that needs no Docker/local binary.
  On a machine without Docker, `SANDBOX_MODE=local` runs the binaries directly on the host instead if
  they're on PATH (nmap from nmap.org, `pip install sqlmap`) - dev only, since that skips container
  isolation.
- **Real, since Phase 1:** each task action is chosen by the LLM (`app/engine/orchestrator.py
  _decide_next_action`, using the task's LlmProfile, else the org's active profile) from a small fixed
  catalog - `nmap`, `sqlmap`, `http_probe`, or `finish` - given the goal, the company's scope rules, and
  what has already run, up to `MAX_ACTIONS` (5) actions per task. Every proposed target is checked against
  the company's scope rules before anything runs; an out-of-scope or unparsable response is rejected and
  the engine falls back to a fixed deterministic order (`nmap` -> `sqlmap` -> `http_probe`) instead, so a
  bad LLM response can never steer execution outside scope or break the task. The LLM also writes the
  agent's narration after each action from the real tool output, and answers chat messages. Without a
  working API key a canned message is used and the reason is shown in the chat and System > Logs.
- **Simulated:** this is still a single action per planning turn, not a full multi-turn tool-calling
  conversation - the model can't ask follow-up questions mid-action or chain several tool calls before
  reporting back. Traffic capture has a working data model + ingestion endpoint but no mitmproxy process is
  started yet - an addon script could post to `POST /api/traffic` later (see `app/core/config.py`).
- A task runs its actions in one go (`progress 0/5 -> up to 5/5`, fewer if the planner stops early) and
  then closes itself. If a guard rule asks for approval, the task pauses; approving the request in the
  Approvals page resumes with that *exact* action (no re-prompting the LLM); denying it tells the planner
  what was rejected so it picks something else. Pausing/resuming a task by hand also continues from where
  it stopped.
- When Docker isn't reachable (and local mode isn't enabled), tool execution fails closed and is logged as
  unavailable rather than
  faking a result - except nmap, which records one clearly-tagged (`extra.simulated: true`) placeholder
  asset so a pure dev environment still has something to look at. It never fabricates a vulnerability
  finding.

## Run locally (no Docker needed)

Easiest: run `python setup.py` from the repository root (it creates the venv, installs dependencies and
generates the secrets in `.env`). Manual steps:

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
copy .env.example .env        # macOS/Linux: cp .env.example .env
python ../setup.py --env-only # fills JWT_SECRET / ENCRYPTION_KEY / POSTGRES_PASSWORD placeholders
uvicorn app.main:app --reload --port 8787
```

First launch auto-creates the SQLite schema (dev convenience only - see `app/main.py`). Open
http://127.0.0.1:8787/docs for the interactive API docs.

With `USE_BACKGROUND_QUEUE=false` (the `.env.example` default), task ticks run in-process via
`asyncio.create_task` instead of needing Redis/arq - good enough to try the whole flow locally.

### Using a local nmap install (SANDBOX_MODE=local)

There is no nmap path setting in `.env`; in local mode the backend looks for `nmap` on your `PATH`
(`app/engine/tools/sandbox.py`). To use a machine-installed nmap:

1. Install nmap from https://nmap.org and set `SANDBOX_MODE=local` in `.env` (dev only - no isolation).
   `SANDBOX_IMAGE` and `DOCKER_HOST` are ignored in this mode.
2. Add the nmap install folder to your `PATH`. On Windows (default install location), in PowerShell:
   ```powershell
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";C:\Program Files (x86)\Nmap", "User")
   ```
3. Reopen your terminal/IDE (running processes don't see `PATH` changes) and check `nmap --version`.
4. Restart the backend (`uvicorn app.main:app`, and the worker if you run one).

If nmap isn't found, the run is logged as unavailable ("'nmap' is not installed or not on PATH") and a
simulated placeholder asset is recorded instead of a real scan.

## Run with Docker Compose (production shape: Postgres + Redis + worker + sandbox)

```bash
python ../setup.py --env-only   # creates .env with generated secrets (compose requires it)
docker compose build
docker compose up -d
docker compose run --rm api alembic upgrade head   # first run only; the api image also runs this on boot
```

This starts: `postgres`, `redis`, `api` (port 8787), `worker` (the arq background worker that actually
executes tool runs - it's the one with Docker socket access, not the api container), and builds (but
doesn't run) the `purpleprobe-toolbox` image the worker launches per nmap/sqlmap invocation.

## Database migrations

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Works against both the SQLite dev fallback and Postgres - no model uses a Postgres-only column type.

Note: `app/main.py`'s dev SQLite auto-create only runs `CREATE TABLE IF NOT EXISTS` (`Base.metadata.
create_all`) - it adds missing *tables*, not missing *columns* on a `dev.db` created by an older version
of a table. If `dev.db` predates a model change (e.g. the `approvals.action_json`/`consumed` columns added
for the Phase 1 planner), either run `alembic upgrade head` against it or delete `dev.db` and restart.

## Multi-tenancy

- `Organization` = the SaaS tenant. `User.org_id`, and every other table's `org_id`, point at it.
- Every router depends on `get_current_org` (from the JWT) and filters by `.org_id == org.id`. Single-row
  fetches go through `app.core.tenancy.get_owned_or_404`, which 404s (not 403) on another tenant's row id,
  so IDs can't be enumerated to discover other orgs' data either.
- `Company` is a different thing from `Organization`: it's the *target* being pentested (what the
  Angular Assets page calls "company"), scoped under one `Organization`. One org can define several
  companies with their own scope rules (domains/IPs/endpoints) - only assets/traffic matching that scope
  are ever touched by the engine.
- Roles: `owner` > `admin` > `operator` (see `app/api/deps.require_role`). Signup's first user is always
  `owner`.

## API shape

Every response is camelCase (`taskId`, `lastActivityAt`, ...) via `app/schemas/common.CamelModel`, so it's
a drop-in match for `purpleprobe_angular/src/app/core/models.ts` - see that project's `data.service.ts`
for the client side of this contract.

## Secrets

LLM provider API keys are encrypted at rest (`app/core/crypto.py`, Fernet) and never serialised back to
the client - only a masked `...a3f2` form. The key comes from a dedicated `ENCRYPTION_KEY` env var, separate
from `JWT_SECRET`, so the two can be rotated independently. Generate one with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

In production (`ENVIRONMENT=production`) the API refuses to start without it. In development, if it is unset
the key is derived from `JWT_SECRET` with a warning. Back the key up and never rotate it casually: changing
it makes already-stored LLM keys undecryptable.

# PurpleProbe

**An open-source, LLM-driven autonomous penetration-testing control room.**
Define a scope, launch a task, and watch an agent recon, probe and report - with every tool command checked
against guardrails you control before it runs.

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)
![Backend](https://img.shields.io/badge/backend-Python%203.12%20%7C%20FastAPI-3776ab)
![Frontend](https://img.shields.io/badge/frontend-Angular%2020-dd0031)

> **Legal and ethical use only.** PurpleProbe is a security-testing tool. Use it only against systems you own
> or have **explicit written authorization** to test. Read the [Disclaimer](#disclaimer-and-usage-restrictions)
> before you install or run anything.

---

## Table of contents

- [What is PurpleProbe?](#what-is-purpleprobe)
- [Features](#features)
- [Screenshots](#screenshots)
- [Project status](#project-status)
- [Architecture](#architecture)
- [Repository layout](#repository-layout)
- [Installation](#installation)
  - [Backend (FastAPI)](#backend-fastapi)
  - [Frontend (Angular)](#frontend-angular)
  - [Run everything together](#run-everything-together)
- [Configuration reference](#configuration-reference)
- [Production notes](#production-notes)
- [Contributing](#contributing)
- [Security reporting](#security-reporting)
- [Origin and attribution](#origin-and-attribution)
- [License](#license)
- [Disclaimer and usage restrictions](#disclaimer-and-usage-restrictions)

---

## What is PurpleProbe?

PurpleProbe is an operator console plus API for running **autonomous penetration tests**. A business signs up,
gets its own isolated organization, defines the companies/targets it is authorized to test, and starts tasks.
An agent loop plans recon and web checks, runs real tools (nmap, sqlmap) inside throwaway sandbox
containers, records findings, traffic and assets, and asks a human for approval when a guardrail rule says so.

It is a Python/FastAPI + Angular re-implementation of the ideas and UI of the
[ARTEX](#origin-and-attribution) project (originally Go + Next.js), released under the same AGPL-3.0 license.

## Features

- **Multi-tenant by design** - every table is scoped by `org_id`; cross-tenant access returns 404, not 403, so
  IDs cannot be enumerated. Roles: `owner` > `admin` > `operator`.
- **Tasks and live findings** - task list and detail with chat, overview, explore chain graph, discoveries,
  test assets, asset coverage, intercept approvals and report tabs.
- **Guardrails** - intercept rules and human approvals: every tool command is checked against the
  organization's rules before it runs.
- **Sandboxed tool execution** - nmap and sqlmap run in short-lived, network-isolated Docker containers
  launched by a dedicated worker (the API container never touches the Docker socket).
- **Scope management** - companies, root domains, IPs, subdomains, services and endpoints; only in-scope assets
  and traffic are ever touched.
- **Traffic log and evidence** - HTTP proxy log model/ingestion endpoint, evidence files and notes workspace.
- **LLM / agent / MCP / skill / tool configuration** - bring your own provider key per organization; keys are
  encrypted at rest (Fernet) and only ever returned masked.
- **Optional Stripe billing** - checkout and webhook, off by default.
- **Light and dark themes**, no UI component library (plain SCSS utility classes).

## Screenshots

All screenshots use **fictional demo data** (a made-up company, "Nimbus Retail", on reserved `.example`
domains and documentation-only IP ranges). No real targets or credentials are shown.

<p align="center">
  <img src="screenshots/dashboard.png" width="900" alt="Mission Control dashboard"><br>
  <em>Mission Control: missions in flight, confirmed exposures, token usage and the live activity stream</em>
</p>

<p align="center">
  <img src="screenshots/tasks.png" width="900" alt="Missions list"><br>
  <em>Missions: goal-driven tasks with progress, severity counts and the model in use</em>
</p>

<p align="center">
  <img src="screenshots/task-chat.png" width="900" alt="Human-in-the-loop chat on a task"><br>
  <em>Human-in-the-loop chat: the operator steers the agent, tool results appear inline</em>
</p>

<p align="center">
  <img src="screenshots/findings.png" width="900" alt="Exposures (findings) table"><br>
  <em>Exposures: every finding across all missions, filterable by severity and status</em>
</p>

<p align="center">
  <img src="screenshots/traffic.png" width="900" alt="Live Wire HTTP traffic log"><br>
  <em>Live Wire: HTTP exchanges with status mix, request rhythm and rule-flagged traffic</em>
</p>

<p align="center">
  <img src="screenshots/system-approvals.png" width="900" alt="Go / No-Go approvals"><br>
  <em>Go / No-Go: risky commands wait for a human to approve or deny</em>
</p>

<p align="center">
  <img src="screenshots/system-intercept.png" width="900" alt="Tripwires (intercept rules)"><br>
  <em>Tripwires: priority-ordered intercept rules with allow / ask / deny policies</em>
</p>

<p align="center">
  <img src="screenshots/dashboard-dark.png" width="900" alt="Dark theme"><br>
  <em>Light and dark themes</em>
</p>

<details>
<summary>More screenshots</summary>

| | |
| --- | --- |
| ![Operator Desk](screenshots/chat.png) **Operator Desk** - all agent conversations in one place | ![Recon](screenshots/discover.png) **Recon** - subdomains, ports, services, credentials, secrets |
| ![Attack Surface](screenshots/assets.png) **Attack Surface** - companies, scope and discovered assets | ![Mission overview](screenshots/task-overview.png) **Mission overview** - progress, tokens and findings |
| ![Brain](screenshots/system-llm.png) **Brain** - LLM profiles, rate limits and thinking mode | ![Operatives](screenshots/system-agents.png) **Operatives** - planner, worker and custom agents |
| ![Connectors](screenshots/system-mcp.png) **Connectors** - MCP servers | ![Playbooks](screenshots/system-skills.png) **Playbooks** - skills the agents read before acting |
| ![Arsenal](screenshots/system-tools.png) **Arsenal** - tool catalog and risk level | ![Black Box](screenshots/system-logs.png) **Black Box** - backend event log |
| ![Mission approvals](screenshots/task-approvals.png) **Mission approvals** - per-mission Go / No-Go queue | |

</details>

## Project status

PurpleProbe is **early (v0.1)**. Be clear-eyed about what is real and what is not yet:

| Area | State |
| --- | --- |
| Auth, organizations, roles, scope, tasks, findings, chat, approvals, logs APIs | Real |
| Guard / intercept pipeline | Real |
| Stripe billing (checkout + webhook) | Real, disabled by default |
| nmap / sqlmap execution in Docker sandbox | Real when Docker is reachable, or with `SANDBOX_MODE=local` and the binaries on PATH (dev only, no isolation); otherwise fails closed (nmap records one clearly-tagged simulated placeholder asset in pure dev so there is something to look at; it never fabricates a vulnerability finding) |
| Autonomous agent loop | **Simulated**: a deterministic heuristic (recon, then a web check), not yet a full LLM planner |
| LLM client | Wired for chat replies when an org configures a working provider key; canned fallback otherwise |
| Traffic capture | Data model and `POST /api/traffic` ingestion exist; no mitmproxy process is started yet |
| Automated tests | `pytest` is set up, the test suite is still to be written - contributions welcome |

## Architecture

```
 Angular 20 SPA  --HTTP/JSON (JWT)-->  FastAPI API  --->  PostgreSQL (or SQLite for local dev)
 (purpleprobe_angular)                 (purpleprobe_backend)
                                            |
                                            +--> Redis + arq worker --> Docker --> toolbox container (nmap, sqlmap)
```

- Responses are camelCase (`app/schemas/common.CamelModel`) and match `purpleprobe_angular/src/app/core/models.ts`.
- With `USE_BACKGROUND_QUEUE=false` (the dev default) task ticks run in-process; no Redis is needed locally.
- Postgres is the production database; SQLite is accepted for zero-setup local development.

## Repository layout

```
purpleprobe_backend/     FastAPI service
  app/api/routers/       auth, targets, tasks, findings, traffic, chat, agents, llm, mcp, skills,
                         tools, intercept, approvals, logs, billing
  app/engine/            agent loop, LLM client, tool wrappers + Docker sandbox
  app/workers/           arq background worker
  alembic/               database migrations
  docker-compose.yml     Postgres + Redis + API + worker + toolbox image
purpleprobe_angular/     Angular 20 operator console
  src/app/               auth, dashboard, tasks, chat, discover, findings, traffic, assets, workspace,
                         system (llm, agents, mcp, skills, tools, intercept, approvals, logs, settings)
screenshots/             Demo screenshots used in this README (fictional data)
LICENSE                  GNU AGPL v3.0
NOTICE                   Attribution for upstream works and third-party material
```

## Installation

### Prerequisites

| Tool | Version | Needed for |
| --- | --- | --- |
| Python | 3.12 | Backend |
| Node.js | 20.19+, 22.12+ or 24+ (npm included) | Frontend (Angular 20) |
| Docker + Docker Compose | recent | Real nmap/sqlmap execution and the production-shaped backend stack (optional for local dev) |

### Backend (FastAPI)

**Option A - local development (no Docker, SQLite):**

```bash
cd purpleprobe_backend
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt

# Windows: copy .env.example .env      macOS / Linux: cp .env.example .env
cp .env.example .env
# Edit .env: set JWT_SECRET and ENCRYPTION_KEY (see Configuration reference for how to generate them)

uvicorn app.main:app --reload --port 8787
```

- Interactive API docs: <http://127.0.0.1:8787/docs>
- Health check: <http://127.0.0.1:8787/api/health>
- The first launch auto-creates the SQLite schema (`dev.db`). This is a development convenience only.

**Option B - Docker Compose (Postgres + Redis + API + worker + sandbox):**

```bash
cd purpleprobe_backend
cp .env.example .env          # set JWT_SECRET and ENCRYPTION_KEY first
docker compose build
docker compose up -d
```

The API listens on port 8787 and runs `alembic upgrade head` on boot. Compose starts `postgres`, `redis`,
`api` and `worker` (the only service with Docker socket access), and builds the `purpleprobe-toolbox` image
that the worker launches per nmap/sqlmap run.

**Database migrations:**

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Works against both SQLite and Postgres.

### Frontend (Angular)

```bash
cd purpleprobe_angular
npm install
npm start                      # ng serve on http://localhost:4200
```

The dev server talks to `http://localhost:8787/api` (see `src/environments/environment.ts`), so start the
backend first. Open <http://localhost:4200>, then use **Sign up** to create your organization and its first
(`owner`) user.

**Production build:**

```bash
# 1. Set your API URL in src/environments/environment.prod.ts (apiUrl)
npm run build:prod             # output: dist/purpleprobe-web
```

Serve `dist/purpleprobe-web` from any static host that returns `index.html` for unknown paths (SPA fallback),
because the app uses path routing. Add the frontend origin to the backend's `CORS_ORIGINS` and `FRONTEND_URL`.

### Run everything together

Terminal 1 - backend:

```bash
cd purpleprobe_backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8787
```

Terminal 2 - frontend:

```bash
cd purpleprobe_angular && npm start
```

Then browse to <http://localhost:4200>.

## Configuration reference

Backend settings are read from `purpleprobe_backend/.env` (see `.env.example`).

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENVIRONMENT` / `DEBUG` | `development` / `true` | Set to `production` / `false` when deploying |
| `DATABASE_URL` | `sqlite+aiosqlite:///./dev.db` | Use `postgresql+asyncpg://user:pass@host:5432/db` in production |
| `JWT_SECRET` | placeholder | **Must be changed.** Signs login tokens. Generate: `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `ENCRYPTION_KEY` | placeholder | **Must be a valid Fernet key.** Encrypts stored LLM API keys; required when `ENVIRONMENT=production`. Generate: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` / `REFRESH_TOKEN_EXPIRE_DAYS` | `720` / `30` | Token lifetimes |
| `CORS_ORIGINS` | `["http://localhost:4200","http://localhost:4300"]` | JSON list of allowed frontend origins |
| `FRONTEND_URL` | `http://localhost:4200` | Used for redirects such as billing |
| `REDIS_URL` / `USE_BACKGROUND_QUEUE` | `redis://localhost:6379/0` / `false` | Enable the arq worker for production |
| `BILLING_ENABLED`, `STRIPE_*` | `false` | Leave disabled unless you configured Stripe; `/billing/checkout` returns 503 otherwise |
| `LLM_DEFAULT_MODEL` | see `.env.example` | Default suggestion in new LLM profile forms; each org supplies its own key |
| `SANDBOX_MODE` | `docker` | `docker` = isolated containers (recommended); `local` = dev-only fallback that runs `nmap`/`sqlmap` directly on the host if they are on PATH (install nmap from [nmap.org](https://nmap.org/download.html), sqlmap via `pip install sqlmap`). No isolation - never use in production |
| `DOCKER_HOST`, `SANDBOX_IMAGE`, `SANDBOX_TIMEOUT_SECONDS` | local daemon / `purpleprobe-toolbox:latest` / `300` | Tool sandbox settings |

Never commit `.env`. It is already listed in the backend `.gitignore`.

## Production notes

- Use Postgres and the Compose stack (or equivalent); run migrations with Alembic.
- Generate a strong `JWT_SECRET` and a separate `ENCRYPTION_KEY` (the API will not start in production
  without the latter). Back up the `ENCRYPTION_KEY` and never rotate it casually: changing it makes existing
  encrypted LLM keys undecryptable. `JWT_SECRET` can be rotated independently (users just sign in again).
- Put the API behind HTTPS and set `CORS_ORIGINS` to your real frontend origin only.
- The worker has Docker socket access by design. Isolate it on a dedicated host or VM, and treat the sandbox
  network settings as security-critical.
- The default Compose Postgres credentials (`purpleprobe`/`purpleprobe`) are for local use only. Change them.
- If you offer a modified PurpleProbe as a network service, AGPL-3.0 section 13 requires you to offer your
  users the corresponding source code.

## Contributing

Contributions of all kinds are welcome: bug reports, features, docs, tests, translations and security
hardening.

**Get in touch by email: [purplesecurityorg@gmail.com](mailto:purplesecurityorg@gmail.com)**

Please email us to:

- propose a feature or larger change before you start working on it,
- ask to take on one of the areas below,
- report a bug you cannot fit into a public issue, or
- collaborate, discuss the roadmap or report problems with licensing and attribution.

Useful places to help:

- a real LLM planner for the agent loop (replacing the heuristic),
- a mitmproxy addon feeding `POST /api/traffic`,
- more sandboxed tools (httpx, nuclei, ffuf, ...),
- a `pytest` suite for the API and guard pipeline, plus frontend tests,
- OpenAPI client generation to replace hand-written Angular models.

Guidelines:

1. Keep changes focused, and describe what and why in your pull request or email.
2. Follow the existing patterns (routers scoped by `org_id`, camelCase schemas, plain SCSS utility classes).
3. Never include secrets, real target data or third-party code with an incompatible license.
4. **Licensing of contributions:** by contributing you agree your work is released under AGPL-3.0 and that you
   have the right to submit it. If you port or reuse material from another project, say so and keep its
   notices (see [NOTICE](NOTICE)).

## Security reporting

If you find a vulnerability in PurpleProbe itself, please **do not open a public issue**. Email
[purplesecurityorg@gmail.com](mailto:purplesecurityorg@gmail.com) with a description and reproduction steps,
and allow reasonable time for a fix before public disclosure.

## Origin and attribution

PurpleProbe is a **derivative work** of ARTEX, an LLM multi-agent autonomous penetration system:

- [Autumn-27/ARTEX](https://github.com/Autumn-27/ARTEX) - original project (Go + Next.js), AGPL-3.0. The
  upstream repository is no longer publicly reachable.
- [jiwoochris/artex-global](https://github.com/jiwoochris/artex-global) - localized edition, AGPL-3.0.

PurpleProbe re-implements that system in Python/FastAPI and Angular, and adds multi-tenant organizations,
Stripe billing and container-sandboxed tool execution. Because it derives from AGPL-3.0 work, PurpleProbe is
itself released under AGPL-3.0. Full attribution and third-party notices are in [NOTICE](NOTICE). The
authors of ARTEX are not affiliated with, and do not endorse, PurpleProbe.

## License

Copyright (C) 2026 Purple Security.

PurpleProbe is free software licensed under the **GNU Affero General Public License v3.0**. See
[LICENSE](LICENSE) for the full text and [NOTICE](NOTICE) for attributions. In short: you may use, modify and
distribute it, but derivative works must also be AGPL-3.0, and if you let others interact with a modified
version over a network you must provide them the corresponding source.

## Disclaimer and usage restrictions

The AGPL license itself does not restrict how the software may be used. The following terms are an
additional covenant carried over from the upstream project and are a serious notice to every user:

- Use this tool to read and study the source code, and to verify its technical principles in a locally
  isolated environment.
- Unless the target is one you own or for which you have **explicit written authorization**, do not scan,
  probe, exploit or attack any website, online service or connected system.
- Using it for illegal intrusion, data theft, denial of service (DoS) or any other destructive or criminal
  activity is strictly prohibited.
- You must comply with all laws on network security, data protection and computer crime in your country and
  region.

This project is provided **"AS IS"**, without warranty of any kind, express or implied. The authors and
contributors are not liable for any direct or indirect damage, data loss, system damage or legal dispute
arising from the use of this tool, whether or not it was used appropriately. Autonomous agents can behave in
unexpected ways: review scope, guardrail rules and approvals before every run. **Downloading, installing or
using this project is deemed to constitute your having read, understood and agreed to the above. All legal
responsibility and consequences rest with the user.**

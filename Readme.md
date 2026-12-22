<div align="center">

<a href="https://purplesecurity.org">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-light.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/logo-dark.png">
    <img src="assets/logo-dark.png" alt="PurpleProbe" width="460">
  </picture>
</a>

### Autonomous AI Pentesting Control Room

**Scope it. Launch it. Watch it hack, with a leash.**

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![Angular](https://img.shields.io/badge/Angular-20-dd0031?logo=angular&logoColor=white)
![Security](https://img.shields.io/badge/Security-Penetration%20Testing-c8102e)
![Sandbox](https://img.shields.io/badge/Sandbox-Docker-2496ed?logo=docker&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-Connectors-8b5cf6)
![Tools](https://img.shields.io/badge/Built--in%20tools-7-84cc16)
![Guardrails](https://img.shields.io/badge/Guardrails-every%20command%20checked-8b5cf6)
[![GitHub stars](https://img.shields.io/github/stars/purpleprobe/purpleprobe?style=social)](https://github.com/purpleprobe/purpleprobe/stargazers)

**An open-source, LLM-driven penetration-testing control room with scope enforcement, human approvals and
evidence built in.** Define a scope, launch a task, and watch an agent recon, probe and report, with every tool
command checked against guardrails you control before it runs.

Built by [PurpleSecurity.org](https://purplesecurity.org) &nbsp;·&nbsp; Open source &nbsp;·&nbsp; Non-profit

[🧭 What is it](#what-is-purpleprobe) &nbsp;•&nbsp;
[⚡ Why it's different](#why-its-different) &nbsp;•&nbsp;
[🧰 Features](#features) &nbsp;•&nbsp;
[🖼️ Screenshots](#screenshots) &nbsp;•&nbsp;
[🏗️ Architecture](#architecture) &nbsp;•&nbsp;
[🚀 Installation](#installation) &nbsp;•&nbsp;
[🤝 Contributing](#contributing)

</div>

---

> **Legal and ethical use only.** PurpleProbe is a security-testing tool. Use it only against systems you own
> or have **explicit written authorization** to test. Read the [Disclaimer](#disclaimer-and-usage-restrictions)
> before you install or run anything.

## Why it's different

Most "AI hacking" demos stop at *the model can run nmap*. PurpleProbe is about everything around the model:

| | |
| --- | --- |
| 🎯 **Scope-locked** | Every target the planner proposes is checked against your scope rules. Out-of-scope calls are dropped, whatever the goal says. |
| 🚧 **A leash, not a suggestion** | Every command passes a guardrail layer first: allow, ask a human, or deny. |
| 🧑‍⚖️ **Human in the loop** | Risky actions wait in a Go / No-Go queue. Approve once and it resumes with that exact action. |
| 📦 **Throwaway sandboxes** | nmap, sqlmap, nuclei, httpx, subfinder and katana run in short-lived containers, never on the host. |
| 🧾 **Evidence, not vibes** | A finding is only recorded when real tool output supports it. If a tool can't run, it says so instead of making something up. |
| 🛟 **Boring fallback** | If the LLM fails or returns nothing useful, the engine falls back to a fixed order instead of improvising. |
| 🏢 **Multi-tenant** | Every organization is isolated; cross-tenant access returns 404, so IDs can't be enumerated. |

---

## ⭐ Join the mission: contributors and partners wanted

**We are looking for contributors and partners to extend this project.**
PurpleProbe is building the open-source future of autonomous, AI-driven penetration testing, and we want you on the team.

- ⭐ **Star this repo** - it takes one click, helps other security teams discover PurpleProbe and keeps the project moving.
- 🛠️ **Become a contributor** - new sandboxed tools, a real LLM planner, tests, docs, integrations. See [Contributing](#contributing).
- 🤝 **Partner with us** - security vendors, MSSPs, researchers and AI teams: let's build something bigger together.

**👉 [Contact PurpleSecurity to get involved](https://purplesecurity.org/contact/)**

---

## Table of contents

- [What is PurpleProbe?](#what-is-purpleprobe)
- [Why it's different](#why-its-different)
- [Features](#features)
- [Screenshots](#screenshots)
- [Project status](#project-status)
- [Architecture](#architecture)
- [Repository layout](#repository-layout)
- [Installation](#installation)
  - [Quick start (recommended)](#quick-start-recommended)
  - [Troubleshooting](#troubleshooting)
  - [Backend (FastAPI)](#backend-fastapi)
  - [Frontend (Angular)](#frontend-angular)
  - [Run everything together](#run-everything-together)
- [Accounts and login](#accounts-and-login)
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
An agent loop plans recon and web checks, runs real tools (nmap, sqlmap, nuclei, httpx, subfinder, katana) inside throwaway sandbox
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
- **Sandboxed tool execution** - nmap, sqlmap, nuclei, httpx, subfinder and katana run in short-lived, network-isolated Docker containers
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
                                            +--> Redis + arq worker --> Docker --> toolbox container (nmap, sqlmap, nuclei, httpx, subfinder, katana)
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

### Quick start (recommended)

```bash
git clone <repo-url> purpleprobe && cd purpleprobe
python setup.py
```

`setup.py` works on Windows, macOS and Linux and needs only Python 3.12+ and Node.js. It creates the backend
virtual environment, installs backend and frontend dependencies, and creates `purpleprobe_backend/.env` with
freshly generated `JWT_SECRET`, `ENCRYPTION_KEY` and database password. It is safe to re-run: it never
overwrites values you already set. Useful flags: `--skip-frontend`, `--skip-backend`, `--env-only`.

Then start the two servers (the script prints these too):

```bash
# Terminal 1 - API (Windows: .venv\Scripts\activate)
cd purpleprobe_backend && source .venv/bin/activate && uvicorn app.main:app --reload --port 8787

# Terminal 2 - web UI
cd purpleprobe_angular && npm start
```

Open <http://localhost:4200> and use **Sign up** to create your organization and its first user.

Prefer Docker for the whole backend (Postgres, Redis, API, worker, sandbox)?

```bash
python setup.py --env-only
cd purpleprobe_backend && docker compose up -d --build
```

The sections below describe the same steps manually.

### Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Invalid ENCRYPTION_KEY format` / `ENCRYPTION_KEY is still the placeholder` | `.env` still has the example placeholder. Run `python setup.py`, or generate one: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"` |
| `.env.example` not found | Restore it from the repository (`git restore purpleprobe_backend/.env.example`), or re-clone |
| Browser shows CORS or network errors | Start the backend first, and make sure the frontend origin is in `CORS_ORIGINS` in `.env` |
| `ng` / `npm start` fails on old Node | Use Node.js 20.19+, 22.12+ or 24+ |
| Tool runs fail with a Docker error | Install and start Docker, or for development only set `SANDBOX_MODE=local` (needs `nmap`/`sqlmap` on PATH) |
| Port 8787 or 4200 already in use | Change the port: `uvicorn ... --port <n>` / `npm start -- --port <n>` (update `apiUrl` in `src/environments/environment.ts` if you move the API) |

### Prerequisites

| Tool | Version | Needed for |
| --- | --- | --- |
| Python | 3.12+ | Backend |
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

# Create .env (Windows PowerShell: Copy-Item .env.example .env | cmd: copy .env.example .env)
cp .env.example .env
# Then set JWT_SECRET and ENCRYPTION_KEY - easiest is `python ../setup.py --env-only`,
# which fills in the placeholders for you (or see Configuration reference to generate them by hand).

uvicorn app.main:app --reload --port 8787
```

- Interactive API docs: <http://127.0.0.1:8787/docs>
- Health check: <http://127.0.0.1:8787/api/health>
- The first launch auto-creates the SQLite schema (`dev.db`). This is a development convenience only.

**Option B - Docker Compose (Postgres + Redis + API + worker + sandbox):**

```bash
cd purpleprobe_backend
cp .env.example .env          # or run `python ../setup.py --env-only` to also generate the secrets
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

## Accounts and login

There is **no default admin user**. Every account is created through the API, and the database starts with no
users. The first person to **Sign up** creates a new organization (the tenant) and becomes its `owner`.

### What signup writes to the database

`POST /api/auth/signup` runs in a single transaction and inserts rows into these tables:

| Table | Row created | Key columns |
| --- | --- | --- |
| `organizations` | The tenant | `id` (UUID), `name`, `slug` (unique, derived from the name), `status` = `trialing` |
| `users` | The first user | `id` (UUID), `org_id` (FK to the organization), `email` (unique), `hashed_password` (bcrypt, never the plain text), `name`, `role` = `owner`, `is_active` = `true`, `last_login_at` |
| `agents`, `intercept_rules` | Default agents and starter guardrail rules for the new org | `org_id` |

Passwords must be at least 12 characters and include an uppercase letter, a lowercase letter, a digit and a
special character. Emails are unique across the whole system, so a second signup with the same email returns
`409`. Signup and login are rate limited to 5 requests per minute per client.

Create an account from the UI (**Sign up** at <http://localhost:4200>) or directly through the API
(JSON keys are camelCase):

```bash
curl -X POST http://127.0.0.1:8787/api/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"orgName":"Acme Security","name":"Ada Admin","email":"ada@example.com","password":"Str0ng!Passphrase"}'
```

### What login does

1. `POST /api/auth/login` with `{"email": "...", "password": "..."}` looks up the row in `users` by `email`.
2. The password is checked against `hashed_password` with bcrypt. Unknown emails and wrong passwords both
   return the same `401 Incorrect email or password`. A disabled user (`is_active = false`) gets `403`.
3. On success `last_login_at` is updated and the API returns an **access token** (default 12 hours) and a
   **refresh token** (default 30 days). Both are JWTs signed with `JWT_SECRET` that carry the user id and the
   organization id.
4. The web app sends `Authorization: Bearer <access token>` on every request. Every query is then filtered by
   that organization id, so tenants cannot see each other's data. `POST /api/auth/refresh` exchanges a refresh
   token for a new pair, and `GET /api/auth/me` returns the current user.

Because tokens are signed with `JWT_SECRET`, changing it signs everyone out. Changing `ENCRYPTION_KEY` does not
affect logins, only stored LLM API keys.

### Inspecting users in the database

With the default SQLite setup the data is in the `dev.db` file, created in the directory you started `uvicorn`
from. Without the `sqlite3` CLI you can query it with Python (the password hash is intentionally not selected):

```bash
python -c "import sqlite3; c=sqlite3.connect('dev.db'); print(c.execute('select u.email,u.role,u.is_active,o.name from users u join organizations o on o.id=u.org_id').fetchall())"
```

With Docker Compose (Postgres):

```bash
docker compose exec postgres psql -U purpleprobe -d purpleprobe -c "select email, role, is_active from users;"
```

### Current limitations

- Only the signup flow creates users. The `invites` table exists, but there are no invite endpoints yet, so a
  second user in the same organization can only be added by inserting rows manually.
- There is no password-reset flow. To reset a password, generate a bcrypt hash with the backend's own helper
  and update the row, for example from `purpleprobe_backend` with the venv active:

  ```bash
  python -c "from app.core.security import hash_password; print(hash_password('New!Passphrase123'))"
  ```

  then `update users set hashed_password = '<hash>' where email = 'ada@example.com';`.
- To disable a user without deleting them, set `is_active` to `false`.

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

**⭐ How to support this project? Star the repo, then [contact PurpleSecurity](https://purplesecurity.org/contact/) to
become a contributor or partner.

Please get in touch to:

- propose a feature or larger change before you start working on it,
- ask to take on one of the areas below,
- report a bug you cannot fit into a public issue, or
- collaborate, discuss the roadmap or report problems with licensing and attribution.

Useful places to help:

- a real LLM planner for the agent loop (replacing the heuristic),
- a mitmproxy addon feeding `POST /api/traffic`,
- more sandboxed tools (nuclei, httpx, subfinder and katana are in; next: ffuf, wafw00f, ...),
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

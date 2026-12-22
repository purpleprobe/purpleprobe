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
  _decide_next_actions`, using the task's LlmProfile, else the org's active profile) from a small fixed
  catalog - `nmap`, `sqlmap`, `http_probe`, or `finish` - given the goal, the company's scope rules, and
  what has already run, up to `MAX_ACTIONS` (8) actions per task. Every proposed target is checked against
  the company's scope rules before anything runs; an out-of-scope or unusable response is rejected and the
  engine falls back to a fixed deterministic order (`nmap` -> `sqlmap` -> `http_probe`) instead, so a bad
  LLM response can never steer execution outside scope or break the task. The LLM also writes the agent's
  narration after each action from the real tool output, and answers chat messages. Without a working API
  key a canned message is used and the reason is shown in the chat and System > Logs.
- **Real, since Phase 2 (scoped-down vs. ARTEX's autonomous versions - see each docstring for exactly
  what's cut):**
  - **Goal decomposition** (`app/engine/orchestrator.py _decompose_goals`/`_evaluate_goals`): at task
    start, a working LLM profile breaks the goal into 3-6 `Goal` rows with a pass/fail criterion each
    (`GET /tasks/{id}/goals`); after every action the LLM re-evaluates which are now conclusively met from
    the real evidence gathered, and the task finishes as soon as every sub-goal is met (not just on the
    action budget or an explicit "finish"). Without a working profile, a task simply has no sub-goals and
    behaves exactly as in Phase 1 (budget/"finish" only).
  - **Finding retest** (`POST /findings/{id}/retest`, `app/engine/orchestrator.py retest_finding`):
    re-runs the finding's exact original check for real and records a reproduced/fixed/inconclusive
    verdict; a `fixed` verdict auto-flips the finding's status. Without a working LLM profile a
    conservative heuristic is used that can declare `reproduced` but never `fixed` on its own (a clean
    negative result alone isn't proof of a fix) - matching ARTEX's own retester.go rule. A guard "ask"/
    "deny" verdict on the re-run fails closed with 409/403 instead of auto-resuming (a standalone retest
    isn't part of a task tick, so it can't be approved from the Approvals page the way a task action can).
  - **Finding case grouping** (`GET /findings/duplicates/suggest`, `POST /findings/cases`,
    `app/engine/orchestrator.py suggest_duplicate_findings`): the LLM suggests likely-duplicate groups
    within one task's un-cased findings with a reason; nothing is merged until the operator confirms via
    `POST /findings/cases` - unlike ARTEX's agent/finding_cases.go, which merges autonomously using
    evidence-browsing tools this engine doesn't have.
  - **Report export** (`GET /tasks/{id}/report`, `GET /findings/cases/{id}/report`,
    `app/services/reports.py`): a deterministic Markdown document (sub-goals, findings, discovery log, or
    case members/summary) - not an LLM-authored historical-consolidation report.
- **Real, since Phase 3 (scoped-down vs. ARTEX's full agentic framework - see the module docstrings):**
  - **Native tool-calling** (`app/engine/llm/client.py generate_tool_call`): action selection uses the
    provider's real tool-calling API (Anthropic `tool_use` / OpenAI-compatible function calling) instead
    of asking the model to write JSON into a text reply and regex-parsing it - the provider validates the
    call's shape against the tool schema itself, so there's no "wrapped the JSON in markdown and parsing
    failed" failure class for this path. The model can request several tool calls in one turn (e.g. a scan
    and a header check together); each one still goes through the same guard/scope check individually and
    is executed in sequence, consuming the same action budget. This is still bounded to the fixed action
    tools (plus whatever MCP connectors/skills are enabled - see Phase 5 below), not an open-ended
    tool-calling conversation with file/shell access.
  - **Context compaction** (`app/engine/orchestrator.py _maybe_compact_history`, `Task.context_digest`):
    once a task's tool-run history passes `COMPACTION_THRESHOLD` (4) runs, the older ones are folded into
    a running summary via one LLM call (a cheap counts-only digest without a profile) so later planning
    prompts see that summary instead of every raw tool output. A plain, synchronous version of ARTEX's
    background hot/cold graph compaction (`agent/compaction.go`) - genuinely low-value at today's action
    budget, but keeps prompts bounded if the budget grows further later.
- **Simulated:** no file access, no shell, no arbitrary tool creation, and no cross-task memory - action
  selection is bounded to the fixed built-in tools, whatever MCP tools are connected, and `finish`.
- **Real, since Phase 4 (scoped-down vs. ARTEX's traffic.go - see the module docstrings for exactly what's
  cut: no content-addressed blob store with compaction/reclaim, no crash-safe staged host-deletion with
  journal/rollback, no FTS, no archive integration):**
  - **Live MITM traffic capture** (`app/engine/traffic/manager.py`, `app/engine/traffic/mitm_addon.py`):
    a real mitmproxy process the API starts/stops per org (`POST /traffic/proxy/start|stop`), capturing
    actual HTTP **and HTTPS** exchanges - headers and bodies, not just method/url/status - and posting
    them to this API. mitmproxy runs in its own isolated venv (see "Live traffic capture setup" below),
    never this app's own - its dependencies broke this app's password hashing the one time it was tried
    in the same venv.
  - **Real-time guard enforcement on live traffic** (`POST /traffic/check`): the addon checks the org's
    `input`-targeted intercept rules before a request reaches the target, and `output`-targeted rules
    before a (buffered) response reaches the client - a "deny" verdict at either stage replaces the flow
    with a synthetic 403 instead of forwarding it, a real live block, not just a flag after the fact. This
    is what makes the seeded "Cloud metadata endpoint blocked" rule (`output`, `169.254.169.254`) actually
    block something instead of only ever mattering for tool commands. The ingest endpoint independently
    re-checks `output` rules too, so flagging stays consistent regardless of what posted the entry.
  - **HAR export** (`GET /traffic/har`) and a **real request/response detail view** (`GET /traffic/{id}`,
    the Live Wire page's expanded row) - headers and bodies, truncated past 200KB and never stored as raw
    bytes for binary content (`app/engine/traffic/bodies.py`).
- **Real, since Phase 5 (scoped-down vs. ARTEX's scheduler.go/mcp_server.go/skills - see the module
  docstrings for exactly what's cut):**
  - **Recurring missions** (`app/engine/scheduler.py`, `TaskSchedule`, System's Tasks page "Recurring"
    panel, `GET/POST/PATCH/DELETE /schedules`): an in-process asyncio poller started in `app/main.py`'s
    lifespan checks every 60s for due schedules and creates a real new Task from each one (the same shape
    "Launch mission" submits), then advances `next_run_at` - `kind="interval"` fires every N minutes from
    the last run, `kind="calendar"` fires at a fixed UTC time of day (optionally one weekday, else every
    day). Scoped down from ARTEX's 6 trigger types (interval/finding/goal/timeout/tool-call/task-create)
    to just the two time-based ones; all times are UTC only, no per-org timezone.
  - **MCP connector consumption** (`app/engine/mcp/client.py`, System > Connectors,
    `GET/POST /mcp`, `POST /mcp/{id}/connect`, `GET /mcp/{id}/tools`, `DELETE /mcp/{id}`): registers an
    external Model Context Protocol server (stdio command or HTTP URL) and discovers its tools for real via
    the actual MCP wire protocol (JSON-RPC 2.0 `initialize`/`tools/list`/`tools/call`) - hand-rolled against
    `httpx` and blocking `subprocess.Popen` (see the module docstring for exactly why: the official `mcp`
    SDK pulls in a `starlette` version that breaks this project's own FastAPI, the same class of problem
    Phase 4's mitmproxy venv had). Every tool from every *connected* server is fed into the planner's
    native tool-calling catalog alongside the built-ins, verified end-to-end against the real official
    reference MCP server (`@modelcontextprotocol/server-everything`, via both stdio and HTTP transports).
    This engine only *consumes* MCP servers - unlike ARTEX, it does not also expose itself as one. Scope-
    rule host checking does not apply to MCP tool calls (arbitrary MCP arguments have no generic "target
    host" concept) - only the standard guard deny/ask check on the command text still applies to them.
  - **Skills** (System > Playbooks, `Skill.content`, `GET/POST/PATCH/DELETE /skills`): a skill is a
    Markdown capability package; every *enabled* org skill's content is folded verbatim into the planner's
    system prompt as extra domain guidance on every planning turn - scoped down from ARTEX's per-agent
    skill binding to one org-wide on/off switch per skill, and skills are never exposed as callable tools
    themselves.
  - **`nuclei`** (`app/engine/tools/nuclei_tool.py`): a 5th built-in tool alongside nmap/sqlmap/http_probe
    - a real template-based vulnerability scan (CVEs, misconfigurations, exposed panels, default creds)
    against one URL, wired exactly like sqlmap/http_probe (same guard/scope check, same sandbox execution
    path). See "nuclei setup" below for installing the binary.
  - **`httpx`** (`app/engine/tools/httpx_tool.py`): a 6th built-in tool - ProjectDiscovery's HTTP prober.
    Fingerprints one URL (status, title, web server, detected technologies, redirects, CDN) and records a
    discovery plus an `endpoint` asset (deduplicated per company). It is recon only, so it never creates a
    finding. Same guard/scope check and sandbox path as nuclei. Not the Python `httpx` library that
    `http_probe` uses in-process - this is the standalone Go CLI. See "httpx setup" below.
  - **`subfinder`** (`app/engine/tools/subfinder_tool.py`): a 7th built-in tool - passive subdomain
    enumeration for one domain from public sources (no traffic reaches the target). Results are stored as
    untested, deduplicated `subdomain` assets plus a discovery, never as findings, and are not fed into
    active tools automatically because discovered names can sit outside the engagement's scope. See
    "subfinder setup" below.
  - **`katana`** (`app/engine/tools/katana_tool.py`): an 8th built-in tool - a shallow web crawl of one URL
    that stays on the same host and maps pages, forms, scripts and parameterised endpoints, so later
    tools (nuclei, sqlmap) can be aimed at real URLs. Stored as untested `endpoint` assets plus a discovery,
    never as findings. See "katana setup" below.
- A task runs its actions in one go (`progress 0/8 -> up to 8/8`, fewer if the planner stops early) and
  then closes itself. If a guard rule asks for approval, the task pauses; approving the request in the
  Approvals page resumes with that *exact* action (no re-prompting the LLM, and any other actions the
  model had batched into the same turn are discarded rather than silently resumed - the next tick decides
  fresh); denying it tells the planner what was rejected so it picks something else. Pausing/resuming a
  task by hand also continues from where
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

### Using local nmap/sqlmap/nuclei/httpx/subfinder/katana installs (SANDBOX_MODE=local)

In `SANDBOX_MODE=docker` (the default) all six tools are already baked into the sandbox image
(`Dockerfile.toolbox` installs `nmap sqlmap nuclei httpx-toolkit subfinder katana` via `apt-get`) - nothing to do. This section is only
for `SANDBOX_MODE=local`, the dev-only fallback that runs the binaries directly on the host (no Docker,
no container isolation) - see `app/engine/tools/sandbox.py`. There's no path setting for any of them in
`.env`; the backend looks for each binary fresh on every call (`shutil.which`, searching `PATH` plus the
running Python's own `Scripts`/`bin` folder, plus `tools/nuclei/` for nuclei specifically) - so installing
one never needs a backend restart, only a new terminal if you change `PATH` itself (step 2 below).

**nmap:**
1. Install nmap from https://nmap.org and set `SANDBOX_MODE=local` in `.env` (dev only - no isolation).
   `SANDBOX_IMAGE` and `DOCKER_HOST` are ignored in this mode.
2. Add the nmap install folder to your `PATH`. On Windows (default install location), in PowerShell:
   ```powershell
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";C:\Program Files (x86)\Nmap", "User")
   ```
3. Reopen your terminal/IDE (running processes don't see `PATH` changes) and check `nmap --version`.

If nmap isn't found, the run is logged as unavailable ("'nmap' is not installed or not on PATH") and a
simulated placeholder asset is recorded instead of a real scan.

**sqlmap:**
1. `pip install sqlmap` in the backend venv (`.venv\Scripts\activate` first). Unlike nmap this needs no
   `PATH` edit - pip installs its console script straight into `.venv\Scripts\sqlmap.exe` (or `.venv/bin/
   sqlmap`), which is exactly where the lookup above already searches first.
2. Verify with `sqlmap --version` or `--version --batch`. Without `--batch` it may print "Press Enter to
   continue..." (an update-check prompt waiting on stdin) - harmless, and irrelevant to the app, since
   every real invocation (`app/engine/tools/sqlmap_tool.py`) always passes `--batch`, which auto-answers
   every such prompt instead of hanging.

If sqlmap isn't found, the action is logged as `tool_not_installed` and no injection result is recorded
for that run (nothing is fabricated).

**nuclei:**
1. Download the Windows release zip from https://github.com/projectdiscovery/nuclei/releases (macOS/Linux:
   your package manager, e.g. `brew install nuclei` or `apt install nuclei`, has it too) and unzip
   `nuclei.exe` into `tools/nuclei/` under this backend folder (`purpleprobe_backend/tools/nuclei/
   nuclei.exe`) - a sibling of `app/`, already in `.gitignore`. No `PATH` edit needed; the lookup above
   checks that folder specifically.
2. Verify with `tools\nuclei\nuclei.exe -version`. The **first real scan** also downloads nuclei's
   template catalog (one-time, a couple hundred MB) to your user profile - expect the first task that
   runs a `nuclei` action to take noticeably longer than later ones.

If nuclei isn't found, the action is logged as `tool_not_installed` and no scan result is recorded for
that run. The default template set (`app/engine/tools/nuclei_tool.py DEFAULT_TAGS`) is a conservative
first pass (CVEs/exposures/misconfigurations/default-logins/tech-detection), not nuclei's full ~10k
template catalog.

**httpx:**
1. Download the Windows release zip from https://github.com/projectdiscovery/httpx/releases (macOS/Linux:
   `brew install httpx`, or `go install github.com/projectdiscovery/httpx/cmd/httpx@latest`) and unzip
   `httpx.exe` into `tools/httpx/` under this backend folder - already in `.gitignore`, and the lookup
   checks it specifically. Make sure it is the ProjectDiscovery build: `tools\httpx\httpx.exe -version`
   should print a ProjectDiscovery banner, not the Python package's CLI help.
2. In Docker mode nothing to do - `Dockerfile.toolbox` installs Kali's `httpx-toolkit` and links it to
   `httpx`. Rebuild the toolbox image once after pulling this change.

If httpx isn't found, the action is logged as `tool_not_installed` and no fingerprint is recorded for that
run. The command (`httpx_tool.build_command`) is deliberately light: one target, `-rate-limit 5`, 15 s
timeout, at most 3 redirects, no wordlists or path brute forcing.

**subfinder:**
1. Download the Windows release zip from https://github.com/projectdiscovery/subfinder/releases (macOS/
   Linux: `brew install subfinder`, or `go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest`)
   and unzip `subfinder.exe` into `tools/subfinder/` under this backend folder - already in `.gitignore`,
   and the lookup checks it specifically. Verify with `tools\subfinder\subfinder.exe -version`.
2. In Docker mode nothing to do - `Dockerfile.toolbox` installs it. Rebuild the toolbox image once.
3. Optional: without API keys subfinder only uses its free sources, so expect fewer results. Keys go in
   subfinder's own `provider-config.yaml`, not in PurpleProbe's `.env`.

If subfinder isn't found, the action is logged as `tool_not_installed` and no result is recorded for that
run. The command (`subfinder_tool.build_command`) is passive-only with default sources, `-rate-limit 10` and
a 3-minute cap; at most 200 names are stored per run.

**katana:**
1. Download the Windows release zip from https://github.com/projectdiscovery/katana/releases (macOS/Linux:
   `brew install katana`, or `go install github.com/projectdiscovery/katana/cmd/katana@latest`) and unzip
   `katana.exe` into `tools/katana/` under this backend folder - already in `.gitignore`, and the lookup
   checks it specifically. Verify with `tools\katana\katana.exe -version`.
2. In Docker mode nothing to do - `Dockerfile.toolbox` installs it. Rebuild the toolbox image once.

If katana isn't found, the action is logged as `tool_not_installed` and no crawl result is recorded for
that run. The command (`katana_tool.build_command`) is a shallow, same-host crawl: depth 2, `-fs fqdn` (links
to other hosts are not followed, so it can't leave the engagement's scope), JavaScript parsing on, static
files skipped, `-rate-limit 10`, a 3-minute cap and no form submission. At most 150 endpoints are stored per
run, as untested `endpoint` assets flagged when they carry query parameters.

### Live traffic capture setup (SANDBOX_MODE-independent - Phase 4)

The Live Wire page can run a real mitmproxy process that intercepts HTTP **and HTTPS** traffic you route
through it. This needs its own, separate virtualenv - **do not** `pip install mitmproxy` into the
backend's main `.venv`; its dependencies (notably a newer `bcrypt`/`cryptography`) broke this app's
password hashing outright the one time this was tried, since `passlib` pins against an older `bcrypt` API.

1. Create the isolated venv and install into it, from `purpleprobe_backend/`:
   ```powershell
   python -m venv .venv-mitm
   .venv-mitm\Scripts\pip install -r requirements-mitm.txt   # .venv-mitm/bin/pip on macOS/Linux
   ```
2. Start the proxy from the Live Wire page (or `POST /api/traffic/proxy/start`, admin/owner only). The
   backend finds `mitmdump` in `.venv-mitm` automatically (`Settings.mitm_venv_dir` to override) and spawns
   it with a scoped API token - see `app/engine/traffic/manager.py`.
3. Point whatever you want captured (a browser, `curl -x`, etc.) at `127.0.0.1:<port>` shown on the page.
   Plain HTTP works immediately; for HTTPS you must download and trust the proxy's CA certificate first
   (the page has a button, or `GET /api/traffic/proxy/ca-cert`) - **this is a real trust decision**:
   anything holding that CA cert can transparently decrypt TLS traffic that trusts it. Only install it in
   a browser profile/VM you're using specifically for this, not your everyday browser.
4. Stop the proxy when you're done (`POST /api/traffic/proxy/stop`) - it's a real listening process, not
   an on-demand CLI tool, and keeps running (and capturing) until you do.

Captured exchanges show up live on the Live Wire page with full request/response headers and bodies
(bodies are truncated past 200KB; binary bodies are replaced with a short tag, never stored as raw bytes -
`app/engine/traffic/bodies.py`). Your org's Intercept rules (System > Intercept) with `target=input` or
`target=output` are enforced on this traffic in real time - a `deny` match blocks the request/response
instead of letting it through, same as it would for a tool command.

### MCP connector setup (Phase 5)

System > Connectors lets you plug in a real Model Context Protocol server and feed its tools into every
task's planner. Registering a `stdio` server is admin/owner-only (it specifies a command this API will
execute as a subprocess - the same risk class as starting the traffic proxy).

1. **Plug in server** (System > Connectors): pick `stdio` (a local command, e.g. `npx -y @modelcontextprotocol/
   server-everything`, or any MCP server your package manager/environment can run) or `http` (a remote
   `/mcp` endpoint implementing "Streamable HTTP").
2. Click **Connect** - this runs the real MCP `initialize` handshake and `tools/list` call
   (`app/engine/mcp/client.py`) and records whatever tools came back (or the error, shown inline, if it
   couldn't connect). Click **Reconnect** any time the server's tool set changes.
3. From then on, every task's planner sees that server's tools alongside nmap/sqlmap/http_probe/nuclei,
   named `mcp__<server id>__<tool name>` in the native tool-calling catalog, and can call them when the
   goal calls for it - note scope-rule host checking does **not** apply to MCP calls (arbitrary MCP tool
   arguments have no generic "target host" concept), only the standard guard deny/ask check does.
4. Click the tool-count number in the table to see exactly what was discovered.

No extra Python dependency is needed for this - see `app/engine/mcp/client.py`'s module docstring for why
the official `mcp` SDK was deliberately not used (it broke this app's own FastAPI, the same class of
problem Phase 4's mitmproxy venv had).

**Windows note:** a `stdio` connector's tool discovery runs a real subprocess from inside a request
handler. This is deliberately implemented with blocking `subprocess.Popen` wrapped in `asyncio.to_thread`,
*not* `asyncio.create_subprocess_exec` - on this platform, `uvicorn app.main:app --reload`'s
multiprocessing-spawned worker ends up on `WindowsSelectorEventLoopPolicy`, under which native asyncio
subprocess calls raise `NotImplementedError` (confirmed by hitting it directly). `subprocess.Popen` has no
such restriction under any event loop, so connectors work the same whether you run with `--reload` or not.

### Skills (Playbooks) (Phase 5)

System > Playbooks lets you write a Markdown "skill" (name, short description, and the actual content).
Every *enabled* skill's content is folded verbatim into the planner's system prompt on every planning turn
for every task in the org - useful for standing guidance you want every mission to follow (e.g. "Always
check for IDOR on numeric IDs in API paths before moving on"). Toggle a skill off to stop including it
without deleting it. Skills are not callable tools themselves, just extra prompt context.

### Recurring missions (Phase 5)

The Missions page's **Recurring** panel lets you schedule a mission template that fires automatically:
either every N minutes (`interval`), or at a fixed time of day in UTC, optionally on one specific weekday
(`calendar`). An in-process poller (`app/engine/scheduler.py`, started in `app/main.py`'s lifespan, no
extra process/Redis needed) checks every 60 seconds for due schedules and creates a real new Task from
each one - identical to using "Launch mission" by hand. Disable a schedule to pause it without losing its
configuration or run history (`runCount`/`lastRunAt` shown in the table); deleting it is permanent.

### Your first task: a walkthrough

The engine has five built-in tools the LLM can pick between per action - `nmap` (port/service scan),
`sqlmap` (SQL injection check against one URL), `http_probe` (one HTTP GET, checked for missing security
headers/misconfigurations), and `nuclei` (template-based vulnerability scan) - plus whatever MCP connector
tools are connected (System > Connectors) and whatever skills are enabled (System > Playbooks), up to
`MAX_ACTIONS` (8) actions per task, see "What's real vs simulated" above. It does **not** do endpoint
discovery, authenticated/signup flows, or directory brute forcing yet (unless an MCP connector adds that
capability) - write the goal and scope around what it can actually do, not around what you want it to
eventually do.

**1. Add an LLM profile first (System > LLM).** Without one, every action falls back to a fixed
`nmap -> sqlmap -> http_probe -> nuclei` order with canned (non-AI) commentary - still functional, just
not AI-driven (and MCP tools/skills are never used without a working LLM profile, since choosing them
needs real tool-calling). Add a profile (e.g. vendor `Anthropic`, a real model id for your account), save
the API key, and click **Activate**.

**2. Add every host you want tested to the company's scope.** Host matching only allows *subdomains
under* a listed host, not sideways to a different host or up to its apex - e.g. having
`apiv1.example.com` in scope does **not** cover `example.com` or vice-versa. List every exact host you
intend to target, either at creation (Assets > Add company) or anytime after with the "+" control on
that company's Scope cell (`POST /companies/{id}/scope` - removing one requires admin/owner,
`DELETE /companies/{id}/scope/{rule_id}`).
- Example: testing both `https://example.com/login` and the `apiv1.example.com` API needs **two** scope
  rows: `example.com` and `apiv1.example.com`.

**3. Create the task.** Target = the bare hostname (no scheme/path) used for the `nmap` step, e.g.
`apiv1.example.com`. Write the goal as a short, factual description that names the exact endpoint(s) you
care about - the goal text is fed into the planner's decision prompt (`app/engine/orchestrator.py
PLANNER_TOOLCALL_SYSTEM_PROMPT`), so naming a URL in it meaningfully steers which one gets tested, as long
as its host is in scope from step 2. For example:

> Baseline security assessment of example.com and apiv1.example.com. Run a port/service scan on
> apiv1.example.com. Check https://example.com/login for SQL injection and for missing security headers or
> misconfigurations, since it handles user credentials. Report any finding with its severity and the
> evidence that supports it.

Avoid goals phrased as multi-stage instructions ("sign up as a user, then exploit..., then...") - nothing
executes that; the planner can only choose from the tools above (plus any connected MCP tools/enabled
skills), and only within one task's run.

**4. Install sqlmap/nuclei for real checks** - see "Using local nmap/sqlmap/nuclei installs" above.
Without them, the sqlmap/nuclei actions fail closed (`tool_not_installed`) and are logged, not silently
skipped.

**5. Watch it run.**
- **Chat** (the task's Main Agent thread) shows the LLM's narration after each action.
- **System > Logs** shows the decision trail: `llm: planner chose <action> (<target>) - ...` lines, and
  `llm: planner response unusable (...)` whenever a proposal was rejected (out of scope or bad JSON) and
  the fallback order was used instead.
- **Approvals** only fires if a guard rule's policy is `ask`/`deny` for that exact command - the seeded
  default rules only match destructive shell patterns and exfil strings, so nmap/sqlmap/http_probe won't
  trigger them unless you've added a custom Intercept rule.
- **Findings** and **Discover** hold the actual evidence (open ports, the sqlmap verdict, missing security
  headers) - read those, not just the chat narration, to judge real results.
- **Overview tab** shows the task's sub-goal checklist (if an LLM profile was configured) and a "Retest"
  button per finding; **Report tab** exports the task as Markdown. **Exposures** (the cross-task findings
  page) adds a "Cases" view, select-and-merge for duplicate findings, and a per-finding retest button too.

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

**Known gap:** the live traffic capture proxy (Phase 4) has no Compose service yet - `docker-compose.yml`
doesn't build/run a mitmproxy container, so `POST /traffic/proxy/start` will fail with "mitmdump not
found" until you either add one (install `requirements-mitm.txt` into its own image, mount/share
`PUBLIC_API_BASE_URL` pointed at the `api` service) or run it on the host as described above. Only the
local dev path (host venv) is validated right now. Similarly, a `stdio`-transport MCP connector (Phase 5)
that shells out to something like `npx` needs that runtime present in the `api` container's image - add
it to `Dockerfile` if you need one in Compose; `http`-transport MCP servers need nothing extra, since
that's a plain outbound HTTP call.

## Database migrations

```bash
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```

Works against both the SQLite dev fallback and Postgres - no model uses a Postgres-only column type.

Note: `app/main.py`'s dev SQLite auto-create only runs `CREATE TABLE IF NOT EXISTS` (`Base.metadata.
create_all`) - it adds missing *tables*, not missing *columns* on a `dev.db` created by an older version
of a table. If `dev.db` predates a model change (e.g. the `approvals.action_json`/`consumed` columns added
for the Phase 1 planner, the `goals`/`finding_cases`/`finding_retests` tables and `findings.case_id`/
`source_tool`/`source_command` columns added for Phase 2, the `tasks.context_digest`/
`context_digest_covers` columns added for Phase 3, the `traffic_entries` header/body/duration columns
added for Phase 4, or the `task_schedules`/`mcp_tools` tables and `mcp_servers.command`/`args`/`url`/
`last_error`/`skills.content` columns added for Phase 5), either run `alembic upgrade head` against it or
delete `dev.db` and restart.

## Multi-tenancy

- `Organization` = the SaaS tenant. `User.org_id`, and every other table's `org_id`, point at it.
- Every router depends on `get_current_org` (from the JWT) and filters by `.org_id == org.id`. Single-row
  fetches go through `app.core.tenancy.get_owned_or_404`, which 404s (not 403) on another tenant's row id,
  so IDs can't be enumerated to discover other orgs' data either.
- `Company` is a different thing from `Organization`: it's the *target* being pentested (what the
  Angular Assets page calls "company"), scoped under one `Organization`. One org can define several
  companies with their own scope rules (domain/ip/cidr/url) - only assets/traffic matching that scope
  are ever touched by the engine. Scope can be set at company creation (`POST /companies`) and edited
  anytime after (`POST`/`DELETE /companies/{id}/scope[/{rule_id}]`, the latter needs admin/owner) - every
  value is validated the same way a task target is (rejects shell metacharacters; `cidr` is checked as a
  real CIDR range), see `app/schemas/targets.ScopeRuleIn`.
  Host matching is subdomain-only in one direction: a scope entry covers itself and its subdomains, not
  its parent domain or unrelated hosts - `apiv1.example.com` in scope does **not** also cover
  `example.com`; list both explicitly if you need them.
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

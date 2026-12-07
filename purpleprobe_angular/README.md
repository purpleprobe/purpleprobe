# PurpleProbe web app

Angular 20 operator console for an autonomous pentesting agent: tasks, live findings, traffic, assets and
guardrails (intercept rules + approvals) in one control room, plus the LLM/agent/MCP/skill/tool configuration
behind them.

This Angular app is a port of the [ARTEX](https://github.com/Autumn-27/ARTEX) /
[artex-global](https://github.com/jiwoochris/artex-global) web console (originally Next.js), so it is a
derivative work released under **AGPL-3.0**; see `../LICENSE` and `../NOTICE`. The architecture follows an
NgModule + `standalone: false` scaffold with lazy-loaded feature modules, a shell with sidebar + top bar,
inline-SVG icons and shared services for auth/toast/confirm/storage. Any sample data in the UI is invented.

All data comes from the API in `../purpleprobe_backend/` through `core/data.service.ts` and
`core/auth.service.ts` (`HttpClient`, base URL in `src/environments/environment*.ts`). Start the backend first.

## Run

```bash
npm install
npm start            # ng serve on http://localhost:4200
```

Open the app and use **Sign up** to create an organization and its first (`owner`) user; `/auth/login` signs
back in. The backend defaults to `http://localhost:8787/api` (`environment.ts`); set your real API URL in
`environment.prod.ts` before a production build.

## Build

```bash
npm run build:prod   # ng build --configuration production -> dist/purpleprobe-web
```

Deploy the contents of `dist/purpleprobe-web` to any static host that serves `index.html` for unknown paths
(SPA fallback), because the app uses path routing (`/tasks/:id?tab=chat`, `/system/llm`, ...).

## Layout

```
src/app/
  core/        models.ts (domain types), data.service.ts (API client), auth.service.ts (JWT auth),
               theme.service.ts (light/dark), storage/toast/confirm services, seo.service.ts
  shared/      icon set, avatar, logo, modal, overlays (toasts/confirm), empty state, severity badge, status
               pill, stat card, chat-panel (conversation list + thread), discover-list, graph-layout.ts
               (shared node/edge positioning math for the two graph views)
  shell/       sidebar (Features / System groups, collapsible) + top bar (search, theme toggle, account menu)
  auth/        /auth/signup, /auth/login
  dashboard/   overview stats, token consumption, activity stream, latest findings
  tasks/       task list + task detail (8 tabs: chat, overview, explore chain, discover, test assets,
               asset coverage, intercept approvals, report)
  chat/        standalone cross-task chat (reuses shared/chat-panel)
  discover/    standalone cross-task discoveries (reuses shared/discover-list)
  findings/    vulnerability table, severity filters
  traffic/     HTTP proxy log
  assets/      companies / root domains / IPs / subdomains / services / endpoints, plus /assets/sync
  workspace/   evidence files + a local notes scratchpad
  system/      llm, agents, mcp, skills, tools, intercept (rules), approvals, logs, settings
```

### Auth

`core/auth.service.ts` authenticates against the backend (`/auth/signup`, `/auth/login`, `/auth/refresh`,
`/auth/me`) with JWT access/refresh tokens. The tokens are kept in browser storage, so serve the app over
HTTPS in production.

### Theming

`src/theme/variables.scss` defines light and dark token sets, toggled by `data-theme` on `<html>`
(`ThemeService`). Buttons, chips, cards, tables and forms are plain utility classes in `src/global.scss`
(`pp-btn`, `pp-card`, `pp-sev`, `pp-dot-status`, `pp-table`, ...) - no UI library. One thing worth knowing if
you add new "solid/dark" surfaces (a button, a code block, a toast): use `--pp-solid` /
`--pp-solid-fg`, not `--pp-ink` - `--pp-ink` is the text-foreground token and inverts between themes, so pairing
it with hardcoded white text or icons goes invisible in dark mode. Also note the global `button { background:
none; border: 0; }` reset in `global.scss`: every custom button class must set its own background/border
explicitly, or it silently falls back to the browser's native chrome (which looks fine in light mode and
breaks in dark mode).

### The two graph views

`tasks/task-chain.component.ts` ("Explore chain") and `tasks/task-coverage.component.ts` ("Asset coverage")
both render nodes on a fixed `(col, row)` grid rather than a real force-directed layout (`shared/graph-layout.ts`
does the positioning math and draws curved SVG edges between node centres). That's enough for the handful of
nodes a task has today and never jitters between renders; swap in a proper layout library (d3-force, Cytoscape)
if task graphs grow large once the backend is real.

import { Severity, TaskStatus } from './models';

export const APP_NAME = 'PurpleProbe';

export interface NavItem {
  label: string;
  path: string;
  icon: string;
  /** One-line description shown as a tooltip and in the topbar breadcrumb. */
  hint: string;
  badgeKey?: 'approvals' | 'findings' | 'tasks';
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

/** Sidebar structure: "Operations" (what the agents are doing now), "Intel" (what they've learned) and
 *  "Engine Room" (how the agents are built and fenced in). Route paths are stable; only the labels are themed. */
export const NAV_GROUPS: NavGroup[] = [
  {
    label: 'Operations',
    items: [
      { label: 'Mission Control', path: '/dashboard', icon: 'grid', hint: 'Live pulse of every mission' },
      { label: 'Operator Desk', path: '/chat', icon: 'chat', hint: 'Talk to your agents' },
      { label: 'Missions', path: '/tasks', icon: 'target', hint: 'Goal-driven engagements in flight', badgeKey: 'tasks' },
      { label: 'War Room', path: '/workspace', icon: 'folder', hint: 'Evidence locker and scratchpad' }
    ]
  },
  {
    label: 'Intel',
    items: [
      { label: 'Recon', path: '/discover', icon: 'radar', hint: 'Subdomains, ports, secrets and credentials' },
      { label: 'Live Wire', path: '/traffic', icon: 'activity', hint: 'Every HTTP exchange on the wire' },
      { label: 'Exposures', path: '/findings', icon: 'bug', hint: 'Confirmed vulnerabilities', badgeKey: 'findings' },
      { label: 'Attack Surface', path: '/assets', icon: 'network', hint: 'Companies, domains and endpoints' },
      { label: 'Surface Sync', path: '/assets/sync', icon: 'refresh-cw', hint: 'Keep the surface map fresh' }
    ]
  },
  {
    label: 'Engine Room',
    items: [
      { label: 'Brain', path: '/system/llm', icon: 'cpu', hint: 'Models, formats and rate limits' },
      { label: 'Operatives', path: '/system/agents', icon: 'bot', hint: 'Planner, worker and custom agents' },
      { label: 'Connectors', path: '/system/mcp', icon: 'plug', hint: 'MCP servers the agents can call' },
      { label: 'Playbooks', path: '/system/skills', icon: 'puzzle', hint: 'Skills the agents read before acting' },
      { label: 'Arsenal', path: '/system/tools', icon: 'wrench', hint: 'Every command a worker can run' },
      { label: 'Tripwires', path: '/system/intercept', icon: 'shield', hint: 'Rules that pause risky commands' },
      { label: 'Go / No-Go', path: '/system/approvals', icon: 'clipboard-check', hint: 'Commands waiting for your sign-off', badgeKey: 'approvals' },
      { label: 'Black Box', path: '/system/logs', icon: 'scroll', hint: 'Backend flight recorder' },
      { label: 'Control Panel', path: '/system/settings', icon: 'sliders', hint: 'Profile, appearance and local data' }
    ]
  }
];

export const SEVERITY_ORDER: Severity[] = ['critical', 'high', 'medium', 'low'];

export const SEVERITY_LABEL: Record<Severity, string> = {
  critical: 'Critical',
  high: 'High',
  medium: 'Medium',
  low: 'Low'
};

export const TASK_STATUS_LABEL: Record<TaskStatus, string> = {
  running: 'Running',
  paused: 'Paused',
  done: 'Done',
  queued: 'Queued'
};

export function timeRangeOptions(): { value: string; label: string }[] {
  return [
    { value: '7d', label: '7 days' },
    { value: '30d', label: '30 days' },
    { value: '3m', label: '3 months' },
    { value: '6m', label: '6 months' },
    { value: '1y', label: '1 year' }
  ];
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function formatTokens(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(n % 1_000_000 === 0 ? 0 : 1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(n % 1_000 === 0 ? 0 : 1)}k`;
  return String(n);
}

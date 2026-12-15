/** PurpleProbe domain model. The backend doesn't exist yet (see purpleprobe_backend/), so every shape here is
 *  served by MockDataService today and is meant to match the future API contract 1:1. */

export type Severity = 'critical' | 'high' | 'medium' | 'low';
export type TaskStatus = 'running' | 'paused' | 'done' | 'queued';
export type FindingStatus = 'confirmed' | 'pending' | 'ignored' | 'fixed';
export type ApprovalStatus = 'pending' | 'approved' | 'denied';
export type RulePolicy = 'allow' | 'ask' | 'deny';
export type LogLevel = 'info' | 'warn' | 'error';
export type AssetKind = 'company' | 'root_domain' | 'ip' | 'subdomain' | 'service' | 'endpoint';
export type GraphNodeKind = 'start' | 'goal' | 'intent' | 'fact' | 'finding' | 'hint';
export type AgentRunState = 'idle' | 'thinking' | 'running' | 'done' | 'error';

export interface Operator {
  id: string;
  name: string;
  email: string;
  role: 'owner' | 'admin' | 'operator';
  avatarSeed: string;
  createdAt: string;
}

export interface OrgAccount {
  id: string;
  name: string;
  slug: string;
  status: 'trialing' | 'active' | 'past_due' | 'canceled';
}

export interface NavCounts {
  approvalsPending: number;
  findingsNew: number;
  tasksRunning: number;
}

export interface ScopeRule {
  id: string;
  kind: 'domain' | 'ip' | 'cidr' | 'url';
  value: string;
  reason?: string;
}

export interface Company {
  id: string;
  name: string;
  assetCount: number;
  scope: string[];
  scopeRules: ScopeRule[];
}

export interface CompanyDeletionPreview {
  companyId: string;
  companyName: string;
  assetsCount: number;
  scopeRulesCount: number;
  tasksCount: number;
  findingsCount: number;
  warnings: string[];
}

export interface CompanyDeletionResult {
  success: boolean;
  message: string;
  deletedCompanyId: string;
  deletedCompanyName: string;
  deletedAssetsCount: number;
  deletedTasksCount: number;
  deletedFindingsCount: number;
}

export interface AssetRecord {
  id: string;
  kind: AssetKind;
  value: string;
  companyId: string;
  tested: boolean;
  discoveredAt: string;
  port?: number;
  service?: string;
}

export interface TaskProgress {
  done: number;
  total: number;
}

export interface Task {
  id: string;
  code: string;
  title: string;
  target: string;
  goal: string;
  status: TaskStatus;
  progress: TaskProgress;
  severityCounts: Record<Severity, number>;
  llmProfile: string;
  startedAt: string;
  lastActivityAt: string;
  starred?: boolean;
  tokensIn: number;
  tokensOut: number;
  tokensCache: number;
}

export interface TaskSchedule {
  id: string;
  companyId: string;
  title: string;
  target: string;
  goal: string;
  llmProfileId?: string | null;
  kind: 'interval' | 'calendar';
  intervalMinutes?: number | null;
  weekday?: number | null;
  timeOfDay?: string | null;
  enabled: boolean;
  lastRunAt?: string | null;
  nextRunAt: string;
  runCount: number;
}

export interface TaskDeletionPreview {
  taskId: string;
  taskCode: string;
  taskTitle: string;
  findingsCount: number;
  conversationsCount: number;
  toolRunsCount: number;
  discoverItemsCount: number;
  warnings: string[];
}

export interface TaskDeletionResult {
  success: boolean;
  message: string;
  deletedTaskId: string;
  deletedTaskCode: string;
  deletedFindingsCount: number;
}

export interface Finding {
  id: string;
  taskId: string;
  taskCode: string;
  severity: Severity;
  name: string;
  summary: string;
  asset: string;
  status: FindingStatus;
  type: string;
  evidenceCount: number;
  time: string;
  sourceTool?: 'nmap' | 'sqlmap' | 'http_probe';
  caseId?: string;
}

export interface Goal {
  id: string;
  taskId: string;
  order: number;
  text: string;
  criterion: string;
  status: 'pending' | 'met';
  evidence: string;
}

export type RetestVerdict = 'reproduced' | 'fixed' | 'inconclusive';

export interface FindingRetest {
  id: string;
  findingId: string;
  verdict: RetestVerdict;
  summary: string;
  evidence: string;
  command: string;
  time: string;
}

export interface FindingCase {
  id: string;
  title: string;
  summary: string;
  status: 'open' | 'closed';
  memberCount: number;
  severityCounts: Record<Severity, number>;
  createdAt: string;
}

export interface FindingCaseSuggestion {
  findingIds: string[];
  reason: string;
}

export interface Report {
  markdown: string;
}

export interface TrafficEntry {
  id: string;
  time: string;
  host: string;
  method: string;
  url: string;
  status: number;
  contentType: string;
  sizeBytes: number;
  flagged?: boolean;
  durationMs?: number;
}

export interface TrafficEntryDetail extends TrafficEntry {
  requestHeaders: Record<string, string>;
  requestBody?: string;
  requestBodyTruncated: boolean;
  responseHeaders: Record<string, string>;
  responseBody?: string;
  responseBodyTruncated: boolean;
}

export interface ProxyStatus {
  running: boolean;
  port?: number;
  pid?: number;
  caCertAvailable: boolean;
}

export interface InterceptRule {
  id: string;
  priority: number;
  name: string;
  target: 'input' | 'output' | 'command';
  matchType: 'regex' | 'string' | 'glob';
  pattern: string;
  policy: RulePolicy;
  enabled: boolean;
}

export interface Approval {
  id: string;
  time: string;
  agent: string;
  taskCode: string;
  command: string;
  reason: string;
  status: ApprovalStatus;
}

export interface LogEntry {
  id: string;
  time: string;
  source: string;
  level: LogLevel;
  message: string;
}

export interface Agent {
  id: string;
  key: string;
  name: string;
  kind: 'builtin' | 'custom';
  description: string;
  mcpCount: number;
  skillCount: number;
  toolCount: number;
  state: AgentRunState;
}

export interface LlmProfile {
  id: string;
  name: string;
  vendor: 'Anthropic' | 'OpenAI' | 'DeepSeek' | 'Local';
  model: string;
  baseUrl: string;
  keyMasked: string;
  active: boolean;
  favorite: boolean;
  rps: number;
  rpm: number;
  contextWindowK: number;
  thinking: 'off' | 'low' | 'medium' | 'high';
}

/** The create/update payload - plain strings for vendor/thinking since reactive form controls built
 *  from a string default (e.g. `['Anthropic']`) infer as `string`, not the narrower union above. */
export interface LlmProfileInput {
  name: string;
  vendor: string;
  model: string;
  baseUrl: string;
  apiKey?: string;
  rps: number;
  rpm: number;
  contextWindowK: number;
  thinking: string;
}

export interface McpServer {
  id: string;
  name: string;
  transport: 'stdio' | 'http';
  command?: string | null;
  args?: string[];
  url?: string | null;
  toolCount: number;
  connected: boolean;
  lastError?: string | null;
}

export interface McpTool {
  id: string;
  name: string;
  description: string;
}

export interface Skill {
  id: string;
  name: string;
  description: string;
  content: string;
  enabled: boolean;
  usedBy: number;
}

export interface Tool {
  id: string;
  name: string;
  category: string;
  description: string;
  dangerous: boolean;
  callsToday: number;
}

export interface DiscoverItem {
  id: string;
  taskId: string;
  type: 'subdomain' | 'port' | 'service' | 'endpoint' | 'credential' | 'secret';
  title: string;
  detail: string;
  time: string;
}

export interface ChatConversation {
  id: string;
  taskId?: string;
  agentKey: string;
  agentName: string;
  title: string;
  lastMessage: string;
  lastTime: string;
  tokensIn: number;
  tokensOut: number;
  tokensCache: number;
  group: 'main' | 'planner' | 'worker';
  state: AgentRunState;
}

export interface ChatMessage {
  id: string;
  conversationId: string;
  role: 'operator' | 'agent' | 'tool';
  toolName?: string;
  content: string;
  time: string;
}

export interface GraphNode {
  id: string;
  kind: GraphNodeKind;
  label: string;
  detail?: string;
  tag?: string;
  state?: 'done' | 'active' | 'pending';
  col: number;
  row: number;
}

export interface GraphEdge {
  from: string;
  to: string;
  kind: 'derives' | 'intent' | 'output' | 'proves';
}

export interface TaskGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface AssetGraphNode {
  id: string;
  kind: AssetKind;
  label: string;
  detail?: string;
  status: 'tested' | 'untested' | 'out_of_scope';
  col: number;
  row: number;
}

export interface AssetGraphEdge {
  from: string;
  to: string;
}

export interface AssetGraph {
  nodes: AssetGraphNode[];
  edges: AssetGraphEdge[];
}

export interface TokenSplit {
  label: string;
  inputTokens: number;
  cacheTokens: number;
  outputTokens: number;
}

export interface ActivityEvent {
  id: string;
  kind: 'tool_use' | 'tool_result' | 'text' | 'thinking';
  agent: string;
  summary: string;
  time: string;
}

export interface Plan {
  id: string;
  key: string;
  name: string;
  priceCents: number;
  interval: string;
  maxConcurrentTasks: number;
  maxCompanies: number;
}

export interface Subscription {
  status: string;
  plan: Plan | null;
  currentPeriodEnd: string | null;
}

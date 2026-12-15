import { HttpClient, HttpParams } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, forkJoin, map, of, switchMap } from 'rxjs';
import { environment } from '../../environments/environment';
import {
  ActivityEvent, Agent, Approval, AssetGraph, AssetRecord, ChatConversation, ChatMessage, Company, CompanyDeletionPreview,
  CompanyDeletionResult, DiscoverItem, Finding, FindingCase, FindingCaseSuggestion, FindingRetest, Goal, InterceptRule,
  LlmProfile, LlmProfileInput, LogEntry, McpServer, McpTool, NavCounts, Plan, ProxyStatus, Report, Skill, Subscription, Task,
  TaskDeletionPreview, TaskDeletionResult, TaskGraph, TaskSchedule, Tool, TokenSplit, TrafficEntry, TrafficEntryDetail
} from './models';

const BASE = environment.apiUrl;

function params(obj: Record<string, string | number | undefined | null>): HttpParams {
  let p = new HttpParams();
  for (const [key, value] of Object.entries(obj)) {
    if (value !== undefined && value !== null && value !== '') p = p.set(key, String(value));
  }
  return p;
}

/**
 * Every call here hits the real PurpleProbe backend (purpleprobe_backend/) over HTTP - the Bearer token
 * is attached by AuthInterceptor. Two read models have no backend table of their own and are derived
 * client-side from data the API already returns: taskGraph()/assetCoverage() (visual layouts, not stored
 * concepts) and navCounts()/activity()/tokenSplit() (small aggregates cheaper to compute here than to add
 * a bespoke endpoint for). Everything else is a direct, typed pass-through.
 */
@Injectable({ providedIn: 'root' })
export class DataService {
  constructor(private http: HttpClient) {}

  navCounts(): Observable<NavCounts> {
    return forkJoin({
      tasks: this.tasks(),
      findings: this.findings(),
      approvals: this.approvals()
    }).pipe(
      map(({ tasks, findings, approvals }) => ({
        approvalsPending: approvals.filter(a => a.status === 'pending').length,
        findingsNew: findings.filter(f => f.status === 'pending').length,
        tasksRunning: tasks.filter(t => t.status === 'running').length
      }))
    );
  }

  companies(): Observable<Company[]> {
    return this.http.get<Company[]>(`${BASE}/companies`);
  }

  createCompany(name: string, scope: { kind: string; value: string; reason?: string }[]): Observable<Company> {
    return this.http.post<Company>(`${BASE}/companies`, { name, scope });
  }

  addScopeRule(companyId: string, rule: { kind: string; value: string; reason?: string }): Observable<Company> {
    return this.http.post<Company>(`${BASE}/companies/${companyId}/scope`, rule);
  }

  removeScopeRule(companyId: string, ruleId: string): Observable<Company> {
    return this.http.delete<Company>(`${BASE}/companies/${companyId}/scope/${ruleId}`);
  }

  getCompanyDeletionPreview(id: string): Observable<CompanyDeletionPreview> {
    return this.http.get<CompanyDeletionPreview>(`${BASE}/companies/${id}/deletion-preview`);
  }

  deleteCompany(id: string): Observable<CompanyDeletionResult> {
    return this.http.delete<CompanyDeletionResult>(`${BASE}/companies/${id}`);
  }

  assets(companyId?: string, kind?: string): Observable<AssetRecord[]> {
    return this.http.get<AssetRecord[]>(`${BASE}/assets`, { params: params({ company_id: companyId, kind }) });
  }

  tasks(): Observable<Task[]> {
    return this.http.get<Task[]>(`${BASE}/tasks`);
  }

  task(id: string): Observable<Task | undefined> {
    return this.http.get<Task>(`${BASE}/tasks/${id}`);
  }

  createTask(payload: { companyId: string; title: string; target: string; goal: string; llmProfileId?: string | null }): Observable<Task> {
    return this.http.post<Task>(`${BASE}/tasks`, payload);
  }

  updateTaskStatus(id: string, status: Task['status']): Observable<Task> {
    return this.http.patch<Task>(`${BASE}/tasks/${id}/status`, { status });
  }

  getTaskDeletionPreview(id: string): Observable<TaskDeletionPreview> {
    return this.http.get<TaskDeletionPreview>(`${BASE}/tasks/${id}/deletion-preview`);
  }

  deleteTask(id: string): Observable<TaskDeletionResult> {
    return this.http.delete<TaskDeletionResult>(`${BASE}/tasks/${id}`);
  }

  taskGoals(taskId: string): Observable<Goal[]> {
    return this.http.get<Goal[]>(`${BASE}/tasks/${taskId}/goals`);
  }

  taskReport(taskId: string): Observable<Report> {
    return this.http.get<Report>(`${BASE}/tasks/${taskId}/report`);
  }

  findings(filter?: { taskId?: string; severity?: string }): Observable<Finding[]> {
    return this.http.get<Finding[]>(`${BASE}/findings`, { params: params({ task_id: filter?.taskId, severity: filter?.severity }) });
  }

  updateFindingStatus(id: string, status: Finding['status']): Observable<Finding> {
    return this.http.patch<Finding>(`${BASE}/findings/${id}/status`, { status });
  }

  retestFinding(id: string): Observable<FindingRetest> {
    return this.http.post<FindingRetest>(`${BASE}/findings/${id}/retest`, {});
  }

  findingRetests(id: string): Observable<FindingRetest[]> {
    return this.http.get<FindingRetest[]>(`${BASE}/findings/${id}/retests`);
  }

  suggestDuplicateFindings(taskId: string): Observable<FindingCaseSuggestion[]> {
    return this.http.get<FindingCaseSuggestion[]>(`${BASE}/findings/duplicates/suggest`, { params: params({ task_id: taskId }) });
  }

  mergeFindings(findingIds: string[], title: string, summary = ''): Observable<FindingCase> {
    return this.http.post<FindingCase>(`${BASE}/findings/cases`, { findingIds, title, summary });
  }

  removeFindingFromCase(findingId: string): Observable<Finding> {
    return this.http.delete<Finding>(`${BASE}/findings/${findingId}/case`);
  }

  findingCases(): Observable<FindingCase[]> {
    return this.http.get<FindingCase[]>(`${BASE}/findings/cases`);
  }

  findingCase(id: string): Observable<FindingCase> {
    return this.http.get<FindingCase>(`${BASE}/findings/cases/${id}`);
  }

  findingCaseReport(id: string): Observable<Report> {
    return this.http.get<Report>(`${BASE}/findings/cases/${id}/report`);
  }

  traffic(taskId?: string, method?: string): Observable<TrafficEntry[]> {
    return this.http.get<TrafficEntry[]>(`${BASE}/traffic`, { params: params({ task_id: taskId, method }) });
  }

  trafficDetail(id: string): Observable<TrafficEntryDetail> {
    return this.http.get<TrafficEntryDetail>(`${BASE}/traffic/${id}`);
  }

  proxyStatus(): Observable<ProxyStatus> {
    return this.http.get<ProxyStatus>(`${BASE}/traffic/proxy/status`);
  }

  startProxy(): Observable<ProxyStatus> {
    return this.http.post<ProxyStatus>(`${BASE}/traffic/proxy/start`, {});
  }

  stopProxy(): Observable<ProxyStatus> {
    return this.http.post<ProxyStatus>(`${BASE}/traffic/proxy/stop`, {});
  }

  downloadCaCert(): Observable<Blob> {
    return this.http.get(`${BASE}/traffic/proxy/ca-cert`, { responseType: 'blob' });
  }

  exportHar(taskId?: string): Observable<object> {
    return this.http.get<object>(`${BASE}/traffic/har`, { params: params({ task_id: taskId }) });
  }

  interceptRules(): Observable<InterceptRule[]> {
    return this.http.get<InterceptRule[]>(`${BASE}/intercept-rules`);
  }

  toggleRule(id: string): Observable<InterceptRule[]> {
    return this.http.post<InterceptRule>(`${BASE}/intercept-rules/${id}/toggle`, {}).pipe(switchMap(() => this.interceptRules()));
  }

  addRule(rule: Omit<InterceptRule, 'id'>): Observable<InterceptRule[]> {
    return this.http.post<InterceptRule>(`${BASE}/intercept-rules`, rule).pipe(switchMap(() => this.interceptRules()));
  }

  deleteRule(id: string): Observable<InterceptRule[]> {
    return this.http.delete<void>(`${BASE}/intercept-rules/${id}`).pipe(switchMap(() => this.interceptRules()));
  }

  approvals(taskId?: string): Observable<Approval[]> {
    return this.http.get<Approval[]>(`${BASE}/approvals`, { params: params({ task_id: taskId }) });
  }

  resolveApproval(id: string, approve: boolean, taskId?: string): Observable<Approval[]> {
    return this.http.post<Approval>(`${BASE}/approvals/${id}/decide`, { approve }).pipe(switchMap(() => this.approvals(taskId)));
  }

  logs(level?: string, search?: string): Observable<LogEntry[]> {
    return this.http.get<LogEntry[]>(`${BASE}/logs`, { params: params({ level, search }) });
  }

  agents(): Observable<Agent[]> {
    return this.http.get<Agent[]>(`${BASE}/agents`);
  }

  llmProfiles(): Observable<LlmProfile[]> {
    return this.http.get<LlmProfile[]>(`${BASE}/llm`);
  }

  createLlmProfile(payload: LlmProfileInput): Observable<LlmProfile> {
    return this.http.post<LlmProfile>(`${BASE}/llm`, payload);
  }

  updateLlmProfile(id: string, payload: LlmProfileInput): Observable<LlmProfile> {
    return this.http.patch<LlmProfile>(`${BASE}/llm/${id}`, payload);
  }

  activateLlmProfile(id: string): Observable<LlmProfile[]> {
    return this.http.post<LlmProfile[]>(`${BASE}/llm/${id}/activate`, {});
  }

  mcpServers(): Observable<McpServer[]> {
    return this.http.get<McpServer[]>(`${BASE}/mcp`);
  }

  registerMcpServer(payload: { name: string; transport: 'stdio' | 'http'; command?: string; args?: string[]; url?: string }): Observable<McpServer> {
    return this.http.post<McpServer>(`${BASE}/mcp`, payload);
  }

  connectMcpServer(id: string): Observable<McpServer> {
    return this.http.post<McpServer>(`${BASE}/mcp/${id}/connect`, {});
  }

  mcpTools(id: string): Observable<McpTool[]> {
    return this.http.get<McpTool[]>(`${BASE}/mcp/${id}/tools`);
  }

  deleteMcpServer(id: string): Observable<void> {
    return this.http.delete<void>(`${BASE}/mcp/${id}`);
  }

  skills(): Observable<Skill[]> {
    return this.http.get<Skill[]>(`${BASE}/skills`);
  }

  createSkill(payload: { name: string; description?: string; content?: string }): Observable<Skill> {
    return this.http.post<Skill>(`${BASE}/skills`, payload);
  }

  updateSkill(id: string, payload: { name?: string; description?: string; content?: string }): Observable<Skill> {
    return this.http.patch<Skill>(`${BASE}/skills/${id}`, payload);
  }

  deleteSkill(id: string): Observable<void> {
    return this.http.delete<void>(`${BASE}/skills/${id}`);
  }

  toggleSkill(id: string): Observable<Skill[]> {
    return this.http.post<Skill[]>(`${BASE}/skills/${id}/toggle`, {});
  }

  schedules(): Observable<TaskSchedule[]> {
    return this.http.get<TaskSchedule[]>(`${BASE}/schedules`);
  }

  createSchedule(payload: {
    companyId: string; title: string; target: string; goal: string; llmProfileId?: string | null;
    kind: 'interval' | 'calendar'; intervalMinutes?: number; weekday?: number; timeOfDay?: string;
  }): Observable<TaskSchedule> {
    return this.http.post<TaskSchedule>(`${BASE}/schedules`, payload);
  }

  updateSchedule(id: string, payload: Partial<Pick<TaskSchedule, 'enabled' | 'title' | 'goal' | 'intervalMinutes' | 'weekday' | 'timeOfDay'>>): Observable<TaskSchedule> {
    return this.http.patch<TaskSchedule>(`${BASE}/schedules/${id}`, payload);
  }

  deleteSchedule(id: string): Observable<void> {
    return this.http.delete<void>(`${BASE}/schedules/${id}`);
  }

  tools(): Observable<Tool[]> {
    return this.http.get<Tool[]>(`${BASE}/tools`);
  }

  discoverItems(taskId?: string): Observable<DiscoverItem[]> {
    return this.http.get<DiscoverItem[]>(`${BASE}/discover`, { params: params({ task_id: taskId }) });
  }

  conversations(taskId?: string): Observable<ChatConversation[]> {
    return this.http.get<ChatConversation[]>(`${BASE}/conversations`, { params: params({ task_id: taskId }) });
  }

  messages(conversationId: string): Observable<ChatMessage[]> {
    return this.http.get<ChatMessage[]>(`${BASE}/conversations/${conversationId}/messages`);
  }

  sendMessage(conversationId: string, content: string): Observable<ChatMessage[]> {
    return this.http.post<ChatMessage[]>(`${BASE}/conversations/${conversationId}/messages`, { content });
  }

  /** No backend table for this - a small layout derived from the task's own findings/discoveries so the
   *  Explore Chain tab still shows something meaningful without a dedicated graph endpoint. */
  taskGraph(taskId: string): Observable<TaskGraph> {
    return forkJoin({ findings: this.findings({ taskId }), discovered: this.discoverItems(taskId) }).pipe(
      map(({ findings, discovered }) => {
        const nodes: TaskGraph['nodes'] = [
          { id: 'root', kind: 'start', label: 'Start', tag: 'root', col: 0, row: Math.max(1, Math.floor((discovered.length + findings.length) / 2)), state: 'done' }
        ];
        const edges: TaskGraph['edges'] = [];
        discovered.forEach((d, i) => {
          const id = `fact-${d.id}`;
          nodes.push({ id, kind: 'fact', label: d.title, detail: d.detail, tag: `fa${i + 1}`, col: 1, row: i, state: 'done' });
          edges.push({ from: 'root', to: id, kind: 'derives' });
        });
        findings.forEach((f, i) => {
          const id = `finding-${f.id}`;
          nodes.push({ id, kind: 'finding', label: f.name, detail: f.summary, tag: `fi${i + 1}`, col: 2, row: i, state: f.status === 'pending' ? 'active' : 'done' });
          edges.push({ from: discovered[i] ? `fact-${discovered[i].id}` : 'root', to: id, kind: 'output' });
        });
        return { nodes, edges };
      })
    );
  }

  /** Same idea as taskGraph(): a layout derived from the task's company + its real assets, not a
   *  stored graph. Lays out company -> root domain -> subdomains -> services -> endpoints by kind. */
  assetCoverage(taskId: string): Observable<AssetGraph> {
    return this.task(taskId).pipe(
      switchMap(task => {
        if (!task) return of({ nodes: [], edges: [] } as AssetGraph);
        return forkJoin({ companies: this.companies(), assets: this.assets() }).pipe(
          map(({ assets }) => {
            const byKind = (kind: string) => assets.filter(a => a.kind === kind);
            const nodes: AssetGraph['nodes'] = [];
            const edges: AssetGraph['edges'] = [];
            const colOf: Record<string, number> = { root_domain: 1, subdomain: 2, service: 3, endpoint: 4 };
            const parentCol: Record<string, number> = { subdomain: 1, service: 2, endpoint: 3 };
            (['root_domain', 'subdomain', 'service', 'endpoint'] as const).forEach(kind => {
              byKind(kind).forEach((a, i) => {
                nodes.push({ id: a.id, kind: a.kind, label: a.value, status: a.tested ? 'tested' : 'untested', col: colOf[kind], row: i });
              });
            });
            const root = byKind('root_domain')[0];
            byKind('subdomain').forEach(sub => {
              if (root) edges.push({ from: root.id, to: sub.id });
            });
            return { nodes, edges };
          })
        );
      })
    );
  }

  activity(): Observable<ActivityEvent[]> {
    return this.logs().pipe(
      map(rows =>
        rows.map(
          (r): ActivityEvent => ({
            id: r.id,
            kind: r.level === 'error' || r.level === 'warn' ? 'tool_result' : 'text',
            agent: r.source,
            summary: r.message,
            time: r.time
          })
        )
      )
    );
  }

  tokenSplit(): Observable<TokenSplit> {
    return this.tasks().pipe(
      map(tasks => {
        const inputTokens = tasks.reduce((sum, t) => sum + t.tokensIn, 0);
        const cacheTokens = tasks.reduce((sum, t) => sum + t.tokensCache, 0);
        const outputTokens = tasks.reduce((sum, t) => sum + t.tokensOut, 0);
        return { label: `${tasks.length} task${tasks.length === 1 ? '' : 's'}`, inputTokens, cacheTokens, outputTokens };
      })
    );
  }

  plans(): Observable<Plan[]> {
    return this.http.get<Plan[]>(`${BASE}/billing/plans`);
  }

  subscription(): Observable<Subscription> {
    return this.http.get<Subscription>(`${BASE}/billing/subscription`);
  }

  checkout(planKey: string): Observable<{ checkoutUrl: string }> {
    return this.http.post<{ checkoutUrl: string }>(`${BASE}/billing/checkout`, { planKey });
  }
}

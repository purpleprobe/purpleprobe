import { Component, OnInit } from '@angular/core';
import { AuthService } from '../core/auth.service';
import { formatTokens } from '../core/constants';
import { DataService } from '../core/data.service';
import { ActivityEvent, Finding, Task, TokenSplit } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-dashboard',
  standalone: false,
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss'
})
export class DashboardComponent implements OnInit {
  loading = true;
  tasks: Task[] = [];
  findings: Finding[] = [];
  activity: ActivityEvent[] = [];
  tokenSplit: TokenSplit = { label: '', inputTokens: 0, cacheTokens: 0, outputTokens: 0 };
  assetCount = 0;
  trafficCount = 0;

  constructor(private data: DataService, private seo: SeoService, private auth: AuthService) {}

  ngOnInit(): void {
    this.seo.setTitle('Mission Control');
    this.data.tasks().subscribe(tasks => (this.tasks = tasks));
    this.data.findings().subscribe(findings => (this.findings = findings));
    this.data.activity().subscribe(rows => (this.activity = rows));
    this.data.tokenSplit().subscribe(split => (this.tokenSplit = split));
    this.data.assets().subscribe(rows => (this.assetCount = rows.length));
    this.data.traffic().subscribe(rows => {
      this.trafficCount = rows.length;
      this.loading = false;
    });
  }

  get greeting(): string {
    const hour = new Date().getHours();
    if (hour < 5) return 'Burning the midnight oil';
    if (hour < 12) return 'Good morning';
    if (hour < 18) return 'Good afternoon';
    return 'Good evening';
  }

  get firstName(): string {
    return this.auth.operator?.name?.split(' ')[0] ?? '';
  }

  get runningTasks(): Task[] {
    return this.tasks.filter(t => t.status === 'running');
  }

  get confirmedFindings(): Finding[] {
    return this.findings.filter(f => f.status === 'confirmed');
  }

  get criticalCount(): number {
    return this.findings.filter(f => f.severity === 'critical').length;
  }

  get highCount(): number {
    return this.findings.filter(f => f.severity === 'high').length;
  }

  get mediumCount(): number {
    return this.findings.filter(f => f.severity === 'medium').length;
  }

  get lowCount(): number {
    return this.findings.filter(f => f.severity === 'low').length;
  }

  get totalTokens(): number {
    return this.tokenSplit.inputTokens + this.tokenSplit.cacheTokens + this.tokenSplit.outputTokens;
  }

  get taskBreakdown(): string {
    const running = this.tasks.filter(t => t.status === 'running').length;
    const paused = this.tasks.filter(t => t.status === 'paused').length;
    const done = this.tasks.filter(t => t.status === 'done').length;
    return `Running ${running} \u00b7 Paused ${paused} \u00b7 Done ${done}`;
  }

  get recentFindings(): Finding[] {
    return [...this.findings].sort((a, b) => +new Date(b.time) - +new Date(a.time)).slice(0, 5);
  }

  pct(part: number): number {
    return this.totalTokens ? Math.round((part / this.totalTokens) * 100) : 0;
  }

  fmt(n: number): string {
    return formatTokens(n);
  }
}

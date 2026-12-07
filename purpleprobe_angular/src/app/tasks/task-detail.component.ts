import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { DataService } from '../core/data.service';
import { Approval, AssetRecord, Finding, Task } from '../core/models';
import { SeoService } from '../core/seo.service';

type TabKey = 'chat' | 'overview' | 'chain' | 'discover' | 'assets' | 'coverage' | 'approvals' | 'report';

const TABS: { key: TabKey; label: string; icon: string }[] = [
  { key: 'chat', label: 'Chat', icon: 'chat' },
  { key: 'overview', label: 'Overview', icon: 'grid' },
  { key: 'chain', label: 'Explore chain', icon: 'network' },
  { key: 'discover', label: 'Discover', icon: 'radar' },
  { key: 'assets', label: 'Test assets', icon: 'server' },
  { key: 'coverage', label: 'Asset coverage', icon: 'target' },
  { key: 'approvals', label: 'Intercept approvals', icon: 'shield' },
  { key: 'report', label: 'Report', icon: 'file-text' }
];

@Component({
  selector: 'pp-task-detail-page',
  standalone: false,
  templateUrl: './task-detail.component.html',
  styleUrl: './task-detail.component.scss'
})
export class TaskDetailComponent implements OnInit {
  readonly tabs = TABS;
  taskId = '';
  task?: Task;
  tab: TabKey = 'chat';
  findings: Finding[] = [];
  approvals: Approval[] = [];
  assets: AssetRecord[] = [];
  notFound = false;

  constructor(private data: DataService, private seo: SeoService, private route: ActivatedRoute, private router: Router) {}

  ngOnInit(): void {
    this.taskId = this.route.snapshot.paramMap.get('id') ?? '';
    this.tab = (this.route.snapshot.queryParamMap.get('tab') as TabKey) || 'chat';
    this.route.queryParamMap.subscribe(params => {
      const next = params.get('tab') as TabKey;
      if (next) this.tab = next;
    });

    this.data.task(this.taskId).subscribe(task => {
      this.task = task;
      this.notFound = !task;
      this.seo.setTitle(task?.title ?? 'Mission');
    });
    this.data.findings({ taskId: this.taskId }).subscribe(rows => (this.findings = rows));
    this.data.assets().subscribe(rows => (this.assets = rows));
    this.data.approvals().subscribe(rows => (this.approvals = rows.filter(a => a.taskCode === this.taskId)));
  }

  setTab(tab: TabKey): void {
    this.router.navigate([], { relativeTo: this.route, queryParams: { tab }, queryParamsHandling: 'merge' });
  }

  resolve(id: string, approve: boolean): void {
    this.data.resolveApproval(id, approve).subscribe(rows => (this.approvals = rows.filter(a => a.taskCode === this.taskId)));
  }

  severitySum(): number {
    if (!this.task) return 0;
    const s = this.task.severityCounts;
    return s.critical + s.high + s.medium + s.low;
  }

  get pendingApprovals(): number {
    return this.approvals.filter(a => a.status === 'pending').length;
  }
}

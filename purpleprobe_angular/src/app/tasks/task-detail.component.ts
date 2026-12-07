import { Component, OnInit } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { DataService } from '../core/data.service';
import { Approval, AssetRecord, Finding, Task, TaskDeletionPreview } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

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

  // Pause/Resume
  updatingStatus = false;

  // Deletion confirmation
  showDeleteConfirm = false;
  deletionPreview: TaskDeletionPreview | null = null;
  loadingPreview = false;
  deleting = false;

  constructor(
    private data: DataService,
    private seo: SeoService,
    private toast: ToastService,
    private route: ActivatedRoute,
    private router: Router
  ) {}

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
    this.data.approvals(this.taskId).subscribe(rows => (this.approvals = rows));
  }

  setTab(tab: TabKey): void {
    this.router.navigate([], { relativeTo: this.route, queryParams: { tab }, queryParamsHandling: 'merge' });
  }

  resolve(id: string, approve: boolean): void {
    this.data.resolveApproval(id, approve, this.taskId).subscribe(rows => (this.approvals = rows));
  }

  severitySum(): number {
    if (!this.task) return 0;
    const s = this.task.severityCounts;
    return s.critical + s.high + s.medium + s.low;
  }

  get pendingApprovals(): number {
    return this.approvals.filter(a => a.status === 'pending').length;
  }

  togglePause(): void {
    if (!this.task || this.updatingStatus) return;

    const newStatus = this.task.status === 'running' ? 'paused' : 'running';
    this.updatingStatus = true;

    this.data.updateTaskStatus(this.taskId, newStatus).subscribe({
      next: task => {
        this.task = task;
        this.updatingStatus = false;
        this.toast.success(newStatus === 'paused' ? 'Task paused' : 'Task resumed');
      },
      error: () => {
        this.updatingStatus = false;
        this.toast.error('Failed to update task status. Please try again.');
      }
    });
  }

  confirmDelete(): void {
    if (!this.task) return;

    this.loadingPreview = true;
    this.showDeleteConfirm = true;
    this.deletionPreview = null;

    this.data.getTaskDeletionPreview(this.taskId).subscribe({
      next: preview => {
        this.loadingPreview = false;
        this.deletionPreview = preview;
      },
      error: () => {
        this.loadingPreview = false;
        this.showDeleteConfirm = false;
        this.toast.error('Failed to load deletion information. Please try again.');
      }
    });
  }

  cancelDelete(): void {
    this.showDeleteConfirm = false;
    this.deletionPreview = null;
    this.loadingPreview = false;
    this.deleting = false;
  }

  executeDelete(): void {
    if (!this.deletionPreview) return;

    this.deleting = true;
    this.data.deleteTask(this.deletionPreview.taskId).subscribe({
      next: result => {
        this.deleting = false;
        this.showDeleteConfirm = false;
        this.toast.success(result.message);
        this.router.navigate(['/tasks']);
      },
      error: err => {
        this.deleting = false;
        const message = err.error?.detail || 'Failed to delete task. Please try again.';
        this.toast.error(message);
      }
    });
  }
}

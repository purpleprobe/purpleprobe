import { Component, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { TASK_STATUS_LABEL } from '../core/constants';
import { DataService } from '../core/data.service';
import { Company, Task, TaskStatus } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

type StatusFilter = TaskStatus | 'all';

@Component({
  selector: 'pp-tasks-list-page',
  standalone: false,
  templateUrl: './tasks-list.component.html',
  styleUrl: './tasks-list.component.scss'
})
export class TasksListComponent implements OnInit {
  readonly statusLabel = TASK_STATUS_LABEL;
  all: Task[] = [];
  companies: Company[] = [];
  statusFilter: StatusFilter = 'all';
  search = '';
  showForm = false;
  creating = false;

  form = this.fb.nonNullable.group({
    companyId: ['', Validators.required],
    title: ['', Validators.required],
    target: ['', Validators.required],
    goal: ['', Validators.required]
  });

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private fb: FormBuilder) {}

  ngOnInit(): void {
    this.seo.setTitle('Missions');
    this.refresh();
    this.data.companies().subscribe(rows => (this.companies = rows));
  }

  refresh(): void {
    this.data.tasks().subscribe(rows => (this.all = rows));
  }

  get filtered(): Task[] {
    const term = this.search.trim().toLowerCase();
    return this.all
      .filter(t => this.statusFilter === 'all' || t.status === this.statusFilter)
      .filter(t => !term || t.title.toLowerCase().includes(term) || t.target.toLowerCase().includes(term) || t.code.includes(term));
  }

  severityTotal(task: Task): number {
    return task.severityCounts.critical + task.severityCounts.high + task.severityCounts.medium + task.severityCounts.low;
  }

  openForm(): void {
    if (!this.companies.length) {
      this.toast.info('Add a company with a defined scope first (see Assets), then create a task against it.');
      return;
    }
    this.form.reset({ companyId: this.companies[0].id, title: '', target: '', goal: '' });
    this.showForm = true;
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    this.creating = true;
    this.data.createTask(this.form.getRawValue()).subscribe({
      next: () => {
        this.creating = false;
        this.showForm = false;
        this.toast.success('Task created - the agent has started working on it.');
        this.refresh();
      },
      error: () => {
        this.creating = false;
        this.toast.error("Couldn't create the task. Please try again.");
      }
    });
  }
}


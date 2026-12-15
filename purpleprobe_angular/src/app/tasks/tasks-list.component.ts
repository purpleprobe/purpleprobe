import { Component, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { TASK_STATUS_LABEL } from '../core/constants';
import { DataService } from '../core/data.service';
import { Company, Task, TaskSchedule, TaskStatus } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

type StatusFilter = TaskStatus | 'all';

const WEEKDAY_LABELS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

@Component({
  selector: 'pp-tasks-list-page',
  standalone: false,
  templateUrl: './tasks-list.component.html',
  styleUrl: './tasks-list.component.scss'
})
export class TasksListComponent implements OnInit {
  readonly statusLabel = TASK_STATUS_LABEL;
  readonly weekdayLabels = WEEKDAY_LABELS;
  all: Task[] = [];
  companies: Company[] = [];
  statusFilter: StatusFilter = 'all';
  search = '';
  showForm = false;
  creating = false;

  showSchedules = false;
  schedules: TaskSchedule[] = [];
  showScheduleForm = false;
  savingSchedule = false;

  form = this.fb.nonNullable.group({
    companyId: ['', Validators.required],
    title: ['', Validators.required],
    target: ['', Validators.required],
    goal: ['', Validators.required]
  });

  scheduleForm = this.fb.nonNullable.group({
    companyId: ['', Validators.required],
    title: ['', Validators.required],
    target: ['', Validators.required],
    goal: ['', Validators.required],
    kind: ['interval' as 'interval' | 'calendar', Validators.required],
    intervalMinutes: [60],
    weekday: [null as number | null],
    timeOfDay: ['09:00']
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

  toggleSchedules(): void {
    this.showSchedules = !this.showSchedules;
    if (this.showSchedules && !this.schedules.length) {
      this.data.schedules().subscribe(rows => (this.schedules = rows));
    }
  }

  openScheduleForm(): void {
    if (!this.companies.length) {
      this.toast.info('Add a company with a defined scope first (see Assets), then create a schedule against it.');
      return;
    }
    this.scheduleForm.reset({
      companyId: this.companies[0].id, title: '', target: '', goal: '',
      kind: 'interval', intervalMinutes: 60, weekday: null, timeOfDay: '09:00'
    });
    this.showScheduleForm = true;
  }

  submitSchedule(): void {
    this.scheduleForm.markAllAsTouched();
    if (this.scheduleForm.invalid) return;
    const raw = this.scheduleForm.getRawValue();
    this.savingSchedule = true;
    this.data
      .createSchedule({
        companyId: raw.companyId, title: raw.title, target: raw.target, goal: raw.goal, kind: raw.kind,
        intervalMinutes: raw.kind === 'interval' ? raw.intervalMinutes : undefined,
        weekday: raw.kind === 'calendar' && raw.weekday !== null ? raw.weekday : undefined,
        timeOfDay: raw.kind === 'calendar' ? raw.timeOfDay : undefined
      })
      .subscribe({
        next: sched => {
          this.savingSchedule = false;
          this.showScheduleForm = false;
          this.schedules = [sched, ...this.schedules];
          this.toast.success('Recurring mission scheduled.');
        },
        error: () => {
          this.savingSchedule = false;
          this.toast.error("Couldn't create the schedule. Please check the fields and try again.");
        }
      });
  }

  toggleScheduleEnabled(s: TaskSchedule): void {
    this.data.updateSchedule(s.id, { enabled: !s.enabled }).subscribe(updated => {
      this.schedules = this.schedules.map(x => (x.id === updated.id ? updated : x));
    });
  }

  deleteSchedule(id: string): void {
    this.data.deleteSchedule(id).subscribe(() => {
      this.schedules = this.schedules.filter(s => s.id !== id);
      this.toast.success('Schedule removed.');
    });
  }

  scheduleSummary(s: TaskSchedule): string {
    if (s.kind === 'interval') {
      return `every ${s.intervalMinutes} min`;
    }
    const day = s.weekday !== null && s.weekday !== undefined ? this.weekdayLabels[s.weekday] : 'every day';
    return `${day} at ${s.timeOfDay} UTC`;
  }
}


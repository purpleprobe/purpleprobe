import { Component, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { DataService } from '../core/data.service';
import { InterceptRule } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-intercept-page',
  standalone: false,
  templateUrl: './intercept.component.html',
  styleUrl: './intercept.component.scss'
})
export class InterceptComponent implements OnInit {
  rules: InterceptRule[] = [];
  showForm = false;

  form = this.fb.nonNullable.group({
    name: ['', Validators.required],
    target: ['command' as InterceptRule['target'], Validators.required],
    matchType: ['string' as InterceptRule['matchType'], Validators.required],
    pattern: ['', Validators.required],
    policy: ['ask' as InterceptRule['policy'], Validators.required]
  });

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private fb: FormBuilder) {}

  ngOnInit(): void {
    this.seo.setTitle('Tripwires');
    this.data.interceptRules().subscribe(rows => (this.rules = [...rows].sort((a, b) => a.priority - b.priority)));
  }

  toggle(id: string): void {
    this.data.toggleRule(id).subscribe(rows => (this.rules = [...rows].sort((a, b) => a.priority - b.priority)));
  }

  remove(id: string): void {
    this.data.deleteRule(id).subscribe(rows => {
      this.rules = [...rows].sort((a, b) => a.priority - b.priority);
      this.toast.success('Rule removed.');
    });
  }

  openForm(): void {
    this.form.reset({ name: '', target: 'command', matchType: 'string', pattern: '', policy: 'ask' });
    this.showForm = true;
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    const value = this.form.getRawValue();
    const priority = (Math.max(0, ...this.rules.map(r => r.priority)) || 0) + 10;
    this.data.addRule({ ...value, priority, enabled: true }).subscribe(rows => {
      this.rules = [...rows].sort((a, b) => a.priority - b.priority);
      this.showForm = false;
      this.toast.success('Rule added.');
    });
  }
}

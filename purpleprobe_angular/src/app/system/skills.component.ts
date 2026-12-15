import { Component, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { DataService } from '../core/data.service';
import { Skill } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-skills-page',
  standalone: false,
  templateUrl: './skills.component.html',
  styleUrl: './skills.component.scss'
})
export class SkillsComponent implements OnInit {
  skills: Skill[] = [];
  showForm = false;
  saving = false;
  editing: Skill | null = null;

  form = this.fb.nonNullable.group({
    name: ['', Validators.required],
    description: [''],
    content: ['']
  });

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private fb: FormBuilder) {}

  ngOnInit(): void {
    this.seo.setTitle('Playbooks');
    this.data.skills().subscribe(rows => (this.skills = rows));
  }

  toggle(id: string): void {
    this.data.toggleSkill(id).subscribe(rows => (this.skills = rows));
  }

  openCreate(): void {
    this.editing = null;
    this.form.reset({ name: '', description: '', content: '' });
    this.showForm = true;
  }

  openEdit(s: Skill): void {
    this.editing = s;
    this.form.reset({ name: s.name, description: s.description, content: s.content });
    this.showForm = true;
  }

  remove(id: string): void {
    this.data.deleteSkill(id).subscribe(() => {
      this.skills = this.skills.filter(s => s.id !== id);
      this.toast.success('Playbook removed.');
    });
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    this.saving = true;
    const raw = this.form.getRawValue();
    const req = this.editing ? this.data.updateSkill(this.editing.id, raw) : this.data.createSkill(raw);
    req.subscribe({
      next: saved => {
        this.saving = false;
        this.showForm = false;
        this.skills = this.editing ? this.skills.map(s => (s.id === saved.id ? saved : s)) : [...this.skills, saved];
        this.toast.success(this.editing ? 'Playbook updated.' : 'Playbook created.');
      },
      error: () => {
        this.saving = false;
        this.toast.error("Couldn't save the playbook. Please try again.");
      }
    });
  }
}

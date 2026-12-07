import { Component, OnInit } from '@angular/core';
import { FormBuilder, Validators } from '@angular/forms';
import { DataService } from '../core/data.service';
import { LlmProfile } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-llm-page',
  standalone: false,
  templateUrl: './llm.component.html',
  styleUrl: './llm.component.scss'
})
export class LlmComponent implements OnInit {
  profiles: LlmProfile[] = [];
  selectedId = '';
  saving = false;

  form = this.fb.nonNullable.group({
    name: ['', Validators.required],
    vendor: ['Anthropic', Validators.required],
    model: ['', Validators.required],
    baseUrl: [''],
    apiKey: [''],
    rps: [0],
    rpm: [0],
    contextWindowK: [128],
    thinking: ['off']
  });

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private fb: FormBuilder) {}

  ngOnInit(): void {
    this.seo.setTitle('Brain');
    this.refresh(true);
  }

  refresh(selectFirst = false): void {
    this.data.llmProfiles().subscribe(rows => {
      this.profiles = rows;
      if (selectFirst) {
        const target = rows.find(p => p.active) ?? rows[0];
        if (target) this.select(target.id);
      }
    });
  }

  get selected(): LlmProfile | undefined {
    return this.profiles.find(p => p.id === this.selectedId);
  }

  select(id: string): void {
    this.selectedId = id;
    const profile = this.profiles.find(p => p.id === id);
    if (profile) {
      this.form.patchValue({
        name: profile.name, vendor: profile.vendor, model: profile.model, baseUrl: profile.baseUrl,
        apiKey: '', rps: profile.rps, rpm: profile.rpm, contextWindowK: profile.contextWindowK, thinking: profile.thinking
      });
    }
  }

  newProfile(): void {
    this.selectedId = '';
    this.form.reset({ name: 'New profile', vendor: 'Anthropic', model: '', baseUrl: '', apiKey: '', rps: 0, rpm: 0, contextWindowK: 128, thinking: 'off' });
  }

  activate(id: string): void {
    this.data.activateLlmProfile(id).subscribe(rows => {
      this.profiles = rows;
      this.toast.success('Profile activated for every agent.');
    });
  }

  save(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    this.saving = true;
    const payload = this.form.getRawValue();
    const request = this.selectedId ? this.data.updateLlmProfile(this.selectedId, payload) : this.data.createLlmProfile(payload);
    request.subscribe({
      next: profile => {
        this.saving = false;
        this.selectedId = profile.id;
        this.toast.success('Profile saved.');
        this.refresh();
      },
      error: () => {
        this.saving = false;
        this.toast.error("Couldn't save the profile. Please try again.");
      }
    });
  }
}


import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormControl, Validators } from '@angular/forms';
import { DataService } from '../core/data.service';
import { AssetKind, AssetRecord, Company, CompanyDeletionPreview } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

interface KindTab {
  key: AssetKind;
  label: string;
  icon: string;
}

const KIND_TABS: KindTab[] = [
  { key: 'company', label: 'Companies', icon: 'building' },
  { key: 'root_domain', label: 'Root domains', icon: 'globe' },
  { key: 'ip', label: 'IPs', icon: 'network' },
  { key: 'subdomain', label: 'Subdomains', icon: 'globe' },
  { key: 'service', label: 'Services', icon: 'plug' },
  { key: 'endpoint', label: 'Endpoints', icon: 'link' }
];

@Component({
  selector: 'pp-assets-page',
  standalone: false,
  templateUrl: './assets.component.html',
  styleUrl: './assets.component.scss'
})
export class AssetsComponent implements OnInit {
  readonly tabs = KIND_TABS;
  companies: Company[] = [];
  assets: AssetRecord[] = [];
  active: AssetKind = 'company';
  showForm = false;
  creating = false;

  // Deletion confirmation
  showDeleteConfirm = false;
  deletionPreview: CompanyDeletionPreview | null = null;
  loadingPreview = false;
  deleting = false;

  form = this.fb.nonNullable.group({
    name: ['', Validators.required],
    scope: this.fb.nonNullable.array<FormControl<string>>([])
  });

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private fb: FormBuilder) {}

  ngOnInit(): void {
    this.seo.setTitle('Attack Surface');
    this.refresh();
  }

  refresh(): void {
    this.data.companies().subscribe(rows => (this.companies = rows));
    this.data.assets().subscribe(rows => (this.assets = rows));
  }

  count(kind: AssetKind): number {
    return kind === 'company' ? this.companies.length : this.assets.filter(a => a.kind === kind).length;
  }

  get rows(): AssetRecord[] {
    return this.assets.filter(a => a.kind === this.active);
  }

  companyName(id: string): string {
    return this.companies.find(c => c.id === id)?.name ?? id;
  }

  openForm(): void {
    this.form.reset({ name: '' });
    this.form.controls.scope.clear();
    this.addScopeField();
    this.showForm = true;
  }

  addScopeField(): void {
    this.form.controls.scope.push(this.fb.nonNullable.control('', Validators.required));
  }

  removeScopeField(index: number): void {
    this.form.controls.scope.removeAt(index);
  }

  submit(): void {
    this.form.markAllAsTouched();
    if (this.form.invalid) return;
    this.creating = true;
    const { name, scope } = this.form.getRawValue();
    const scopeRules = scope
      .filter(v => v.trim())
      .map(value => ({ kind: /^\d+\.\d+\.\d+\.\d+/.test(value) ? 'ip' : 'domain', value: value.trim() }));
    this.data.createCompany(name, scopeRules).subscribe({
      next: () => {
        this.creating = false;
        this.showForm = false;
        this.toast.success('Company added.');
        this.refresh();
      },
      error: () => {
        this.creating = false;
        this.toast.error("Couldn't add the company. Please try again.");
      }
    });
  }

  confirmDelete(company: Company): void {
    this.loadingPreview = true;
    this.showDeleteConfirm = true;
    this.deletionPreview = null;

    this.data.getCompanyDeletionPreview(company.id).subscribe({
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
    this.data.deleteCompany(this.deletionPreview.companyId).subscribe({
      next: result => {
        this.deleting = false;
        this.showDeleteConfirm = false;
        this.deletionPreview = null;
        this.toast.success(result.message);
        this.refresh();
      },
      error: err => {
        this.deleting = false;
        const message = err.error?.detail || 'Failed to delete company. Please try again.';
        this.toast.error(message);
      }
    });
  }
}


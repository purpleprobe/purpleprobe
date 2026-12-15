import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormControl, Validators } from '@angular/forms';
import { DataService } from '../core/data.service';
import { AssetKind, AssetRecord, Company, CompanyDeletionPreview, ScopeRule } from '../core/models';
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

  // Inline "add to scope" control, keyed by company id (only one open at a time in practice).
  addingScopeFor: string | null = null;
  scopeDraft: Record<string, string> = {};
  savingScope = false;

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
      .map(value => ({ kind: this.guessScopeKind(value.trim()), value: value.trim() }));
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

  /** Best-effort kind inference from a free-text scope entry - the operator never has to pick a kind by hand. */
  private guessScopeKind(value: string): string {
    if (/^\d+\.\d+\.\d+\.\d+\/\d+$/.test(value)) return 'cidr';
    if (/^\d+\.\d+\.\d+\.\d+$/.test(value)) return 'ip';
    if (/^https?:\/\//i.test(value)) return 'url';
    return 'domain';
  }

  openScopeAdd(companyId: string): void {
    this.addingScopeFor = companyId;
    this.scopeDraft[companyId] = this.scopeDraft[companyId] ?? '';
  }

  cancelScopeAdd(): void {
    this.addingScopeFor = null;
  }

  submitScopeAdd(company: Company): void {
    const raw = (this.scopeDraft[company.id] ?? '').trim();
    if (!raw) return;
    this.savingScope = true;
    this.data.addScopeRule(company.id, { kind: this.guessScopeKind(raw), value: raw }).subscribe({
      next: updated => {
        this.savingScope = false;
        this.scopeDraft[company.id] = '';
        this.addingScopeFor = null;
        this.applyCompanyUpdate(updated);
        this.toast.success('Added to scope.');
      },
      error: err => {
        this.savingScope = false;
        this.toast.error(err.error?.detail || "Couldn't add that to scope.");
      }
    });
  }

  removeScope(company: Company, rule: ScopeRule): void {
    this.data.removeScopeRule(company.id, rule.id).subscribe({
      next: updated => {
        this.applyCompanyUpdate(updated);
        this.toast.success('Removed from scope.');
      },
      error: err => {
        this.toast.error(err.error?.detail || "Couldn't remove that from scope (requires admin/owner role).");
      }
    });
  }

  private applyCompanyUpdate(updated: Company): void {
    this.companies = this.companies.map(c => (c.id === updated.id ? updated : c));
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


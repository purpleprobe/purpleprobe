import { Component, OnInit } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { SEVERITY_ORDER } from '../core/constants';
import { DataService } from '../core/data.service';
import { Finding, FindingCase, Severity } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

type SeverityFilter = Severity | 'all';
type ViewMode = 'findings' | 'cases';

@Component({
  selector: 'pp-findings-page',
  standalone: false,
  templateUrl: './findings.component.html',
  styleUrl: './findings.component.scss'
})
export class FindingsComponent implements OnInit {
  readonly severities = SEVERITY_ORDER;
  all: Finding[] = [];
  cases: FindingCase[] = [];
  severityFilter: SeverityFilter = 'all';
  search = '';
  highlightId: string | null = null;
  view: ViewMode = 'findings';

  selected = new Set<string>();
  retesting = new Set<string>();
  showMergeForm = false;
  mergeTitle = '';
  mergeSummary = '';
  merging = false;

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService, private route: ActivatedRoute) {}

  ngOnInit(): void {
    this.seo.setTitle('Exposures');
    this.highlightId = this.route.snapshot.queryParamMap.get('highlight');
    this.refresh();
  }

  refresh(): void {
    this.data.findings().subscribe(rows => (this.all = rows));
    this.data.findingCases().subscribe(rows => (this.cases = rows));
  }

  count(severity: SeverityFilter): number {
    return severity === 'all' ? this.all.length : this.all.filter(f => f.severity === severity).length;
  }

  get filtered(): Finding[] {
    const term = this.search.trim().toLowerCase();
    return this.all
      .filter(f => this.severityFilter === 'all' || f.severity === this.severityFilter)
      .filter(f => !term || f.name.toLowerCase().includes(term) || f.asset.toLowerCase().includes(term) || f.type.toLowerCase().includes(term))
      .sort((a, b) => +new Date(b.time) - +new Date(a.time));
  }

  setFilter(s: SeverityFilter): void {
    this.severityFilter = s;
  }

  setView(v: ViewMode): void {
    this.view = v;
  }

  exportFiltered(): void {
    const rows = this.filtered;
    const lines = [
      '# Exposures export',
      '',
      `Generated ${new Date().toISOString()} - ${rows.length} finding(s)`,
      '',
      ...rows.map(f => `## [${f.severity.toUpperCase()}] ${f.name}\n\n- Asset: \`${f.asset}\`\n- Type: ${f.type}\n- Status: ${f.status}\n- Task: ${f.taskCode}\n\n${f.summary}\n`)
    ];
    this.downloadMarkdown(lines.join('\n'), 'exposures-export.md');
    this.toast.success(`Exported ${rows.length} finding(s).`);
  }

  private downloadMarkdown(markdown: string, filename: string): void {
    const blob = new Blob([markdown], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
  }

  toggleSelect(id: string, event: Event): void {
    event.stopPropagation();
    if (this.selected.has(id)) this.selected.delete(id);
    else this.selected.add(id);
  }

  isSelected(id: string): boolean {
    return this.selected.has(id);
  }

  get selectedFindings(): Finding[] {
    return this.all.filter(f => this.selected.has(f.id));
  }

  get canMergeSelected(): boolean {
    const rows = this.selectedFindings;
    if (rows.length < 2) return false;
    const taskIds = new Set(rows.map(f => f.taskId));
    return taskIds.size === 1;
  }

  openMergeForm(): void {
    if (!this.canMergeSelected) {
      this.toast.error('Select at least 2 findings from the same mission to merge them into a case.');
      return;
    }
    this.mergeTitle = this.selectedFindings[0]?.name ?? '';
    this.mergeSummary = '';
    this.showMergeForm = true;
  }

  cancelMerge(): void {
    this.showMergeForm = false;
  }

  confirmMerge(): void {
    if (!this.mergeTitle.trim()) return;
    this.merging = true;
    const ids = Array.from(this.selected);
    this.data.mergeFindings(ids, this.mergeTitle.trim(), this.mergeSummary.trim()).subscribe({
      next: () => {
        this.merging = false;
        this.showMergeForm = false;
        this.selected.clear();
        this.toast.success('Merged into a new case.');
        this.refresh();
      },
      error: err => {
        this.merging = false;
        this.toast.error(err.error?.detail || "Couldn't merge those findings.");
      }
    });
  }

  retest(finding: Finding, event: Event): void {
    event.stopPropagation();
    if (!finding.sourceTool || this.retesting.has(finding.id)) return;
    this.retesting.add(finding.id);
    this.data.retestFinding(finding.id).subscribe({
      next: result => {
        this.retesting.delete(finding.id);
        const verdictLabel = { reproduced: 'still reproducible', fixed: 'fixed', inconclusive: 'inconclusive' }[result.verdict];
        const message = `Retest of "${finding.name}": ${verdictLabel}. ${result.summary}`;
        if (result.verdict === 'fixed') this.toast.success(message);
        else this.toast.info(message);
        this.refresh();
      },
      error: err => {
        this.retesting.delete(finding.id);
        this.toast.error(err.error?.detail || 'Retest failed.');
      }
    });
  }

  isRetesting(id: string): boolean {
    return this.retesting.has(id);
  }

  downloadCaseReport(c: FindingCase, event: Event): void {
    event.stopPropagation();
    this.data.findingCaseReport(c.id).subscribe({
      next: report => this.downloadMarkdown(report.markdown, `case-${c.id}.md`),
      error: () => this.toast.error("Couldn't generate the case report.")
    });
  }
}


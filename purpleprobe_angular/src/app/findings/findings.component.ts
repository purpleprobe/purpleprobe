import { Component, OnInit } from '@angular/core';
import { ActivatedRoute } from '@angular/router';
import { SEVERITY_ORDER } from '../core/constants';
import { DataService } from '../core/data.service';
import { Finding, Severity } from '../core/models';
import { SeoService } from '../core/seo.service';

type SeverityFilter = Severity | 'all';

@Component({
  selector: 'pp-findings-page',
  standalone: false,
  templateUrl: './findings.component.html',
  styleUrl: './findings.component.scss'
})
export class FindingsComponent implements OnInit {
  readonly severities = SEVERITY_ORDER;
  all: Finding[] = [];
  severityFilter: SeverityFilter = 'all';
  search = '';
  highlightId: string | null = null;

  constructor(private data: DataService, private seo: SeoService, private route: ActivatedRoute) {}

  ngOnInit(): void {
    this.seo.setTitle('Exposures');
    this.highlightId = this.route.snapshot.queryParamMap.get('highlight');
    this.data.findings().subscribe(rows => (this.all = rows));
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
}

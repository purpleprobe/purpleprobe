import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { LogEntry, LogLevel } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-logs-page',
  standalone: false,
  templateUrl: './logs.component.html',
  styleUrl: './logs.component.scss'
})
export class LogsComponent implements OnInit {
  all: LogEntry[] = [];
  level: 'all' | LogLevel = 'all';
  search = '';
  paused = false;
  cleared = false;

  constructor(private data: DataService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Black Box');
    this.data.logs().subscribe(rows => (this.all = rows));
  }

  get filtered(): LogEntry[] {
    if (this.cleared) return [];
    const term = this.search.trim().toLowerCase();
    return this.all
      .filter(l => this.level === 'all' || l.level === this.level)
      .filter(l => !term || l.message.toLowerCase().includes(term) || l.source.toLowerCase().includes(term));
  }

  count(level: 'all' | LogLevel): number {
    return level === 'all' ? this.all.length : this.all.filter(l => l.level === level).length;
  }

  clear(): void {
    this.cleared = true;
  }
}

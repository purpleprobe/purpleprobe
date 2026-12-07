import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { Approval } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-approvals-page',
  standalone: false,
  templateUrl: './approvals.component.html',
  styleUrl: './approvals.component.scss'
})
export class ApprovalsComponent implements OnInit {
  all: Approval[] = [];
  filter: 'all' | Approval['status'] = 'pending';

  constructor(private data: DataService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Go / No-Go');
    this.refresh();
  }

  refresh(): void {
    this.data.approvals().subscribe(rows => (this.all = [...rows].sort((a, b) => +new Date(b.time) - +new Date(a.time))));
  }

  get filtered(): Approval[] {
    return this.filter === 'all' ? this.all : this.all.filter(a => a.status === this.filter);
  }

  count(status: 'all' | Approval['status']): number {
    return status === 'all' ? this.all.length : this.all.filter(a => a.status === status).length;
  }

  resolve(id: string, approve: boolean): void {
    this.data.resolveApproval(id, approve).subscribe(rows => (this.all = [...rows].sort((a, b) => +new Date(b.time) - +new Date(a.time))));
  }
}

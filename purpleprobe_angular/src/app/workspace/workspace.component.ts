import { Component, OnInit } from '@angular/core';
import { SeoService } from '../core/seo.service';
import { StorageService } from '../core/storage.service';

interface WorkFile {
  id: string;
  name: string;
  kind: 'image' | 'log' | 'doc' | 'dump';
  taskCode: string;
  size: string;
  addedAt: string;
}

const FILES: WorkFile[] = [
  { id: 'wf1', name: 'admin-console-login.png', kind: 'image', taskCode: 't-nimbus-web', size: '214 KB', addedAt: '50 min ago' },
  { id: 'wf2', name: 'sqlmap-search-dump.log', kind: 'log', taskCode: 't-nimbus-web', size: '38 KB', addedAt: '5 h ago' },
  { id: 'wf3', name: 'orders-idor-poc.http', kind: 'doc', taskCode: 't-nimbus-api', size: '2 KB', addedAt: '3 h ago' },
  { id: 'wf4', name: 'dc01-hashes.txt', kind: 'dump', taskCode: 't-nimbus-edge', size: '6 KB', addedAt: '2 d ago' },
  { id: 'wf5', name: 'kerberoast-ticket.kirbi', kind: 'dump', taskCode: 't-nimbus-edge', size: '1 KB', addedAt: '2 d ago' }
];

const ICON: Record<WorkFile['kind'], string> = { image: 'eye', log: 'scroll', doc: 'file-text', dump: 'database' };
const NOTE_KEY = 'pp-workspace-notes';

@Component({
  selector: 'pp-workspace-page',
  standalone: false,
  templateUrl: './workspace.component.html',
  styleUrl: './workspace.component.scss'
})
export class WorkspaceComponent implements OnInit {
  files = FILES;
  notes = '';

  constructor(private seo: SeoService, private storage: StorageService) {}

  ngOnInit(): void {
    this.seo.setTitle('War Room');
    this.notes =
      this.storage.getSync<string>(NOTE_KEY) ??
      'Scratchpad for this engagement.\n\n- Admin console creds work on the dashboard but not the /api/users endpoint directly - check if it needs a different cookie.\n- Follow up on the checkout race condition once the pay endpoint is back in scope.';
  }

  onNotesChange(value: string): void {
    this.notes = value;
    this.storage.setSync(NOTE_KEY, value);
  }

  iconFor(kind: WorkFile['kind']): string {
    return ICON[kind];
  }
}

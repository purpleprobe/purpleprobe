import { Component, Input, OnChanges, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { DiscoverItem } from '../core/models';

const TYPE_ICON: Record<DiscoverItem['type'], string> = {
  subdomain: 'network',
  port: 'server',
  service: 'plug',
  endpoint: 'link',
  credential: 'key',
  secret: 'lock'
};

/** Passive/active recon discoveries, shared by the standalone /discover page and a task's "Discover" tab. */
@Component({
  selector: 'pp-discover-list',
  standalone: false,
  template: `
    @if (items.length) {
      <ul class="disco-list">
        @for (item of items; track item.id) {
          <li class="pp-card pp-card-pad">
            <span class="icon" [class]="item.type"><pp-icon [name]="iconFor(item.type)" /></span>
            <div class="body">
              <div class="row">
                <strong>{{ item.title }}</strong>
                <span class="pp-chip">{{ item.type }}</span>
              </div>
              <p>{{ item.detail }}</p>
            </div>
            <time class="pp-muted">{{ item.time | timeAgo }}</time>
          </li>
        }
      </ul>
    } @else {
      <pp-empty icon="radar" title="Nothing discovered yet" text="Subdomains, ports, credentials and secrets found during recon will show up here." />
    }
  `,
  styles: [`
    .disco-list { display: flex; flex-direction: column; gap: 0.7rem; }
    .disco-list li { display: flex; align-items: flex-start; gap: 0.9rem; }
    .icon { width: 36px; height: 36px; border-radius: 10px; display: grid; place-items: center; flex: none; background: var(--pp-g100); color: var(--pp-g600); }
    .icon.credential, .icon.secret { background: var(--pp-critical-tint); color: var(--pp-critical); }
    .icon.port, .icon.service { background: var(--pp-blue-tint); color: var(--pp-blue); }
    .body { flex: 1; min-width: 0; }
    .row { display: flex; align-items: center; gap: 0.6rem; flex-wrap: wrap; }
    .row strong { font-size: 0.9rem; }
    p { color: var(--pp-g600); font-size: 0.84rem; margin-top: 0.3rem; line-height: 1.5; }
    time { flex: none; font-size: 0.78rem; white-space: nowrap; }
  `]
})
export class DiscoverListComponent implements OnInit, OnChanges {
  @Input() taskId?: string;
  items: DiscoverItem[] = [];

  private initialised = false;

  constructor(private data: DataService) {}

  ngOnInit(): void {
    // A plain `<pp-discover-list />` with no `[taskId]` binding never fires ngOnChanges.
    this.initialised = true;
    this.load();
  }

  ngOnChanges(): void {
    if (this.initialised) this.load();
  }

  private load(): void {
    this.data.discoverItems(this.taskId).subscribe(rows => {
      this.items = [...rows].sort((a, b) => +new Date(b.time) - +new Date(a.time));
    });
  }

  iconFor(type: DiscoverItem['type']): string {
    return TYPE_ICON[type];
  }
}

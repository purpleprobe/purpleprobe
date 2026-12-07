import { Component, HostListener, OnDestroy, OnInit } from '@angular/core';
import { NavigationEnd, Router } from '@angular/router';
import { Subscription, filter } from 'rxjs';
import { AuthService } from '../core/auth.service';
import { NAV_GROUPS } from '../core/constants';
import { DataService } from '../core/data.service';
import { NavCounts } from '../core/models';
import { StorageService } from '../core/storage.service';
import { ThemeService } from '../core/theme.service';

const COLLAPSE_KEY = 'pp-sidebar-collapsed';

@Component({
  selector: 'pp-shell',
  standalone: false,
  templateUrl: './shell.component.html',
  styleUrl: './shell.component.scss'
})
export class ShellComponent implements OnInit, OnDestroy {
  readonly navGroups = NAV_GROUPS;
  collapsed = false;
  drawerOpen = false;
  menuOpen = false;
  counts: NavCounts = { approvalsPending: 0, findingsNew: 0, tasksRunning: 0 };
  crumb: { group: string; label: string; hint: string } = { group: 'Operations', label: 'Mission Control', hint: '' };

  private subs = new Subscription();

  constructor(
    public auth: AuthService,
    public theme: ThemeService,
    private data: DataService,
    private storage: StorageService,
    private router: Router
  ) {
    this.collapsed = this.storage.getSync<boolean>(COLLAPSE_KEY) ?? false;
  }

  ngOnInit(): void {
    this.refreshCounts();
    this.updateCrumb(this.router.url);
    this.subs.add(
      this.router.events.pipe(filter(e => e instanceof NavigationEnd)).subscribe(e => {
        this.drawerOpen = false;
        this.menuOpen = false;
        this.updateCrumb((e as NavigationEnd).urlAfterRedirects);
      })
    );
  }

  ngOnDestroy(): void {
    this.subs.unsubscribe();
  }

  refreshCounts(): void {
    this.data.navCounts().subscribe(counts => (this.counts = counts));
  }

  /** The longest nav path that prefixes the URL wins, so /assets/sync beats /assets and /tasks/42 maps to Missions. */
  private updateCrumb(url: string): void {
    const path = url.split(/[?#]/)[0];
    let best: { group: string; label: string; hint: string; len: number } | null = null;
    for (const group of this.navGroups) {
      for (const item of group.items) {
        const hit = path === item.path || path.startsWith(item.path + '/');
        if (hit && (!best || item.path.length > best.len)) best = { group: group.label, label: item.label, hint: item.hint, len: item.path.length };
      }
    }
    if (best) this.crumb = { group: best.group, label: best.label, hint: best.hint };
  }

  badgeFor(key?: 'approvals' | 'findings' | 'tasks'): number {
    if (key === 'approvals') return this.counts.approvalsPending;
    if (key === 'findings') return this.counts.findingsNew;
    if (key === 'tasks') return this.counts.tasksRunning;
    return 0;
  }

  toggleCollapse(): void {
    this.collapsed = !this.collapsed;
    this.storage.setSync(COLLAPSE_KEY, this.collapsed);
  }

  toggleMenu(): void {
    this.menuOpen = !this.menuOpen;
  }

  logout(): void {
    this.menuOpen = false;
    this.auth.logout();
    this.router.navigate(['/auth/login']);
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: Event): void {
    const target = event.target as HTMLElement;
    if (!target.closest('.dd-menu')) this.menuOpen = false;
  }

  @HostListener('document:keydown', ['$event'])
  onShortcut(event: KeyboardEvent): void {
    if ((event.metaKey || event.ctrlKey) && (event.key === 'j' || event.key === 'k')) {
      event.preventDefault();
      // The command bar is a styled placeholder today (see shell.component.html); wire it to a real command
      // palette once there's enough cross-entity data (tasks + findings + assets) to make search worthwhile.
      document.getElementById('pp-search')?.focus();
    }
  }
}

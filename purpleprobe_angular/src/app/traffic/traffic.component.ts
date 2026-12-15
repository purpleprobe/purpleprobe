import { Component, OnDestroy, OnInit } from '@angular/core';
import { formatBytes } from '../core/constants';
import { DataService } from '../core/data.service';
import { ProxyStatus, TrafficEntry, TrafficEntryDetail } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

type StatusFilter = 'all' | '2xx' | '3xx' | '4xx' | '5xx' | 'flagged';
type SortKey = 'time' | 'host' | 'status' | 'size';

const PAGE_SIZE = 100;
const SPARK_BUCKETS = 28;

const STATUS_TEXT: Record<number, string> = {
  200: 'OK', 201: 'Created', 202: 'Accepted', 204: 'No Content', 301: 'Moved', 302: 'Found', 304: 'Not Modified',
  307: 'Temp Redirect', 308: 'Perm Redirect', 400: 'Bad Request', 401: 'Unauthorized', 403: 'Forbidden', 404: 'Not Found',
  405: 'Method Not Allowed', 409: 'Conflict', 418: "I'm a teapot", 422: 'Unprocessable', 429: 'Too Many Requests',
  500: 'Server Error', 501: 'Not Implemented', 502: 'Bad Gateway', 503: 'Unavailable', 504: 'Gateway Timeout'
};

@Component({
  selector: 'pp-traffic-page',
  standalone: false,
  templateUrl: './traffic.component.html',
  styleUrl: './traffic.component.scss'
})
export class TrafficComponent implements OnInit, OnDestroy {
  all: TrafficEntry[] = [];
  rows: TrafficEntry[] = [];
  method = 'all';
  statusFilter: StatusFilter = 'all';
  host = 'all';
  search = '';
  sortKey: SortKey = 'time';
  sortDir: 'asc' | 'desc' = 'desc';
  expandedId: string | null = null;
  limit = PAGE_SIZE;

  methods: string[] = [];
  hosts: string[] = [];
  counts: Record<StatusFilter, number> = { all: 0, '2xx': 0, '3xx': 0, '4xx': 0, '5xx': 0, flagged: 0 };
  totalBytes = 0;
  maxSize = 1;
  spark: { height: number; title: string }[] = [];

  // Live mitmproxy capture (Phase 4)
  proxy: ProxyStatus = { running: false, caCertAvailable: false };
  proxyBusy = false;
  details = new Map<string, TrafficEntryDetail>();
  loadingDetail: string | null = null;
  private pollHandle: ReturnType<typeof setInterval> | null = null;

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService) {}

  ngOnInit(): void {
    this.seo.setTitle('Live Wire');
    this.data.traffic().subscribe(rows => {
      this.all = rows;
      this.methods = Array.from(new Set(rows.map(t => t.method)));
      this.hosts = Array.from(new Set(rows.map(t => t.host))).sort();
      this.totalBytes = rows.reduce((sum, t) => sum + t.sizeBytes, 0);
      this.maxSize = Math.max(1, ...rows.map(t => t.sizeBytes));
      this.counts = {
        all: rows.length,
        '2xx': rows.filter(t => this.bucket(t.status) === '2xx').length,
        '3xx': rows.filter(t => this.bucket(t.status) === '3xx').length,
        '4xx': rows.filter(t => this.bucket(t.status) === '4xx').length,
        '5xx': rows.filter(t => this.bucket(t.status) === '5xx').length,
        flagged: rows.filter(t => t.flagged).length
      };
      this.buildSpark();
      this.refresh();
    });
    this.refreshProxyStatus();
    this.pollHandle = setInterval(() => this.refreshProxyStatus(), 5000);
  }

  ngOnDestroy(): void {
    if (this.pollHandle) clearInterval(this.pollHandle);
  }

  refreshProxyStatus(): void {
    this.data.proxyStatus().subscribe({
      next: status => (this.proxy = status),
      error: () => {}
    });
  }

  toggleProxy(): void {
    if (this.proxyBusy) return;
    this.proxyBusy = true;
    const call = this.proxy.running ? this.data.stopProxy() : this.data.startProxy();
    call.subscribe({
      next: status => {
        this.proxyBusy = false;
        this.proxy = status;
        this.toast.success(status.running ? `Proxy listening on 127.0.0.1:${status.port}` : 'Proxy stopped');
      },
      error: err => {
        this.proxyBusy = false;
        this.toast.error(err.error?.detail || 'Could not change proxy state.');
      }
    });
  }

  downloadCaCert(): void {
    this.data.downloadCaCert().subscribe({
      next: blob => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'purpleprobe-mitm-ca-cert.pem';
        a.click();
        URL.revokeObjectURL(url);
      },
      error: () => this.toast.error('No CA certificate yet - start the proxy at least once first.')
    });
  }

  exportHar(): void {
    this.data.exportHar().subscribe({
      next: har => {
        const blob = new Blob([JSON.stringify(har, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = 'purpleprobe-traffic.har';
        a.click();
        URL.revokeObjectURL(url);
        this.toast.success('HAR exported.');
      },
      error: () => this.toast.error("Couldn't export HAR.")
    });
  }

  detailFor(id: string): TrafficEntryDetail | undefined {
    return this.details.get(id);
  }

  headerEntries(headers: Record<string, string> | undefined): [string, string][] {
    return headers ? Object.entries(headers) : [];
  }

  get errorCount(): number {
    return this.counts['4xx'] + this.counts['5xx'];
  }

  get errorRate(): number {
    return this.counts.all ? Math.round((this.errorCount / this.counts.all) * 100) : 0;
  }

  get filtersActive(): boolean {
    return !!this.search.trim() || this.method !== 'all' || this.statusFilter !== 'all' || this.host !== 'all';
  }

  get remaining(): number {
    return Math.max(0, this.rows.length - this.limit);
  }

  mixPct(bucket: StatusFilter): number {
    return this.counts.all ? (this.counts[bucket] / this.counts.all) * 100 : 0;
  }

  /** Re-applies filters + sort. Called from the template on every control change instead of recomputing in a getter per change-detection pass. */
  refresh(): void {
    const term = this.search.trim().toLowerCase();
    const dir = this.sortDir === 'asc' ? 1 : -1;
    this.rows = this.all
      .filter(t => this.method === 'all' || t.method === this.method)
      .filter(t => this.host === 'all' || t.host === this.host)
      .filter(t => this.statusFilter === 'all' || (this.statusFilter === 'flagged' ? !!t.flagged : this.bucket(t.status) === this.statusFilter))
      .filter(t => !term || t.host.toLowerCase().includes(term) || t.url.toLowerCase().includes(term) || String(t.status).includes(term) || t.method.toLowerCase() === term)
      .sort((a, b) => dir * this.compare(a, b));
    this.limit = PAGE_SIZE;
  }

  setStatus(filter: StatusFilter): void {
    this.statusFilter = this.statusFilter === filter ? 'all' : filter;
    this.refresh();
  }

  setMethod(method: string): void {
    this.method = method;
    this.refresh();
  }

  sortBy(key: SortKey): void {
    if (this.sortKey === key) this.sortDir = this.sortDir === 'asc' ? 'desc' : 'asc';
    else {
      this.sortKey = key;
      this.sortDir = key === 'host' ? 'asc' : 'desc';
    }
    this.refresh();
  }

  ariaSort(key: SortKey): string {
    return this.sortKey === key ? (this.sortDir === 'asc' ? 'ascending' : 'descending') : 'none';
  }

  clearFilters(): void {
    this.search = '';
    this.method = 'all';
    this.statusFilter = 'all';
    this.host = 'all';
    this.refresh();
  }

  filterToHost(host: string): void {
    this.host = host;
    this.refresh();
  }

  toggle(id: string): void {
    this.expandedId = this.expandedId === id ? null : id;
    if (this.expandedId && !this.details.has(id)) {
      this.loadingDetail = id;
      this.data.trafficDetail(id).subscribe({
        next: detail => {
          this.details.set(id, detail);
          if (this.loadingDetail === id) this.loadingDetail = null;
        },
        error: () => {
          if (this.loadingDetail === id) this.loadingDetail = null;
          this.toast.error("Couldn't load the full request/response.");
        }
      });
    }
  }

  showMore(): void {
    this.limit += PAGE_SIZE;
  }

  bucket(status: number): StatusFilter {
    if (status >= 500) return '5xx';
    if (status >= 400) return '4xx';
    if (status >= 300) return '3xx';
    return '2xx';
  }

  statusClass(status: number): string {
    const b = this.bucket(status);
    return b === '5xx' ? 'err' : b === '4xx' ? 'warn' : b === '3xx' ? 'redirect' : 'ok';
  }

  statusText(status: number): string {
    return STATUS_TEXT[status] ?? '';
  }

  size(bytes: number): string {
    return formatBytes(bytes);
  }

  sizePct(bytes: number): number {
    return Math.max(3, Math.round((bytes / this.maxSize) * 100));
  }

  /** "application/json; charset=utf-8" -> "json", "text/html" -> "html". */
  shortType(contentType: string): string {
    const main = (contentType || '').split(';')[0].trim();
    const sub = main.split('/')[1] ?? main;
    return sub.split('+').pop() || '-';
  }

  /** Splits a URL into a bold path and a muted query string; tolerates relative URLs. */
  parts(url: string): { path: string; query: string } {
    try {
      const u = new URL(url, 'http://x');
      return { path: u.pathname, query: u.search };
    } catch {
      const i = url.indexOf('?');
      return i < 0 ? { path: url, query: '' } : { path: url.slice(0, i), query: url.slice(i) };
    }
  }

  fullUrl(t: TrafficEntry): string {
    return /^https?:\/\//i.test(t.url) ? t.url : `https://${t.host}${t.url.startsWith('/') ? '' : '/'}${t.url}`;
  }

  copyUrl(t: TrafficEntry): void {
    this.copy(this.fullUrl(t), 'URL copied');
  }

  copyCurl(t: TrafficEntry): void {
    const url = this.fullUrl(t).replace(/'/g, "'\\''");
    this.copy(`curl -i -X ${t.method} '${url}'`, 'cURL command copied');
  }

  private copy(text: string, message: string): void {
    navigator.clipboard?.writeText(text).then(
      () => this.toast.success(message),
      () => this.toast.error('Clipboard is not available in this browser context.')
    );
  }

  private compare(a: TrafficEntry, b: TrafficEntry): number {
    switch (this.sortKey) {
      case 'host': return a.host.localeCompare(b.host) || +new Date(a.time) - +new Date(b.time);
      case 'status': return a.status - b.status;
      case 'size': return a.sizeBytes - b.sizeBytes;
      default: return +new Date(a.time) - +new Date(b.time);
    }
  }

  /** Request-rate histogram across the captured time span, normalised to the busiest bucket. */
  private buildSpark(): void {
    if (!this.all.length) {
      this.spark = [];
      return;
    }
    const times = this.all.map(t => +new Date(t.time));
    const min = Math.min(...times);
    const span = Math.max(1, Math.max(...times) - min);
    const buckets = new Array<number>(SPARK_BUCKETS).fill(0);
    for (const t of times) buckets[Math.min(SPARK_BUCKETS - 1, Math.floor(((t - min) / span) * SPARK_BUCKETS))]++;
    const peak = Math.max(1, ...buckets);
    this.spark = buckets.map((n, i) => ({
      height: n ? Math.max(8, Math.round((n / peak) * 100)) : 4,
      title: `${n} request${n === 1 ? '' : 's'} \u00b7 ${new Date(min + (span / SPARK_BUCKETS) * i).toLocaleTimeString()}`
    }));
  }
}

import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { AssetRecord } from '../core/models';
import { SeoService } from '../core/seo.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-asset-sync-page',
  standalone: false,
  templateUrl: './asset-sync.component.html',
  styleUrl: './asset-sync.component.scss'
})
export class AssetSyncComponent implements OnInit {
  assets: AssetRecord[] = [];
  syncing = false;

  constructor(private data: DataService, private seo: SeoService, private toast: ToastService) {}

  ngOnInit(): void {
    this.seo.setTitle('Surface Sync');
    this.data.assets().subscribe(rows => (this.assets = [...rows].sort((a, b) => +new Date(b.discoveredAt) - +new Date(a.discoveredAt))));
  }

  get recent(): AssetRecord[] {
    return this.assets.slice(0, 8);
  }

  syncNow(): void {
    this.syncing = true;
    setTimeout(() => {
      this.syncing = false;
      this.toast.success('Surface sync queued. New subdomains and services will appear here as recon reports them back.');
    }, 900);
  }
}

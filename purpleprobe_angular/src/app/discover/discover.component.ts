import { Component, OnInit } from '@angular/core';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-discover-page',
  standalone: false,
  template: `
    <div class="pp-page pp-page-narrow">
      <div class="pp-page-head">
        <div>
          <h1 class="pp-h1">Recon</h1>
          <p class="pp-sub">Everything the probe has sniffed out across every mission - subdomains, open ports, credentials and secrets.</p>
        </div>
      </div>
      <pp-discover-list />
    </div>
  `
})
export class DiscoverComponent implements OnInit {
  constructor(private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Recon');
  }
}

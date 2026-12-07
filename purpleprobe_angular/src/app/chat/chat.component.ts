import { Component, OnInit } from '@angular/core';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-chat-page',
  standalone: false,
  template: `
    <div class="pp-page full">
      <div class="pp-page-head">
        <div>
          <h1 class="pp-h1">Operator Desk</h1>
          <p class="pp-sub">Every conversation with your agents, across every mission, in one place.</p>
        </div>
      </div>
      <pp-chat-panel />
    </div>
  `,
  styles: [`.full { display: flex; flex-direction: column; height: calc(100vh - var(--pp-topbar-h)); padding-bottom: 1.4rem; }`]
})
export class ChatComponent implements OnInit {
  constructor(private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Operator Desk');
  }
}

import { Component, Input } from '@angular/core';

/** A quiet "nothing here yet" panel: an icon in a soft circle, a line of copy, and an optional CTA. */
@Component({
  selector: 'pp-empty',
  standalone: false,
  template: `
    <div class="empty">
      <span class="art"><pp-icon [name]="icon" [stroke]="1.6" /></span>
      <h3>{{ title }}</h3>
      @if (text) { <p>{{ text }}</p> }
      @if (ctaLabel && ctaLink) {
        <a class="pp-btn pp-btn-primary" [routerLink]="ctaLink">{{ ctaLabel }}</a>
      }
      <ng-content />
    </div>
  `,
  styles: [`
    .empty { display: flex; flex-direction: column; align-items: center; text-align: center; padding: 3rem 1.5rem; }
    .art { width: 56px; height: 56px; border-radius: 16px; background: var(--pp-g100); color: var(--pp-g400); display: grid; place-items: center; font-size: 1.6rem; margin-bottom: 1.1rem; }
    h3 { font-size: 1.05rem; font-weight: 700; }
    p { color: var(--pp-g400); max-width: 380px; margin: 0.5rem 0 1.2rem; line-height: 1.6; font-size: 0.88rem; }
    h3:last-child { margin-bottom: 0; }
  `]
})
export class EmptyStateComponent {
  @Input() title = '';
  @Input() text = '';
  @Input() icon = 'folder';
  @Input() ctaLabel = '';
  @Input() ctaLink: string | unknown[] = '';
}

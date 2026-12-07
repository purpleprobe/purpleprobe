import { Component, Input } from '@angular/core';

/** A small metric card: icon + label on top, a big number, optional coloured sub-line. Used across the dashboard
 *  stat row and inside per-page summary strips (findings, assets, traffic). */
@Component({
  selector: 'pp-stat-card',
  standalone: false,
  template: `
    <div class="pp-card stat">
      <div class="head">
        <pp-icon [name]="icon" />
        <span>{{ label }}</span>
      </div>
      <strong [class]="tone">{{ value }}</strong>
      @if (sub) { <small [class]="subTone">{{ sub }}</small> }
    </div>
  `,
  styles: [`
    :host { display: block; min-width: 0; }
    .stat { height: 100%; padding: 1rem 1.1rem; display: flex; flex-direction: column; gap: 0.3rem; min-width: 0; }
    .head { display: flex; align-items: center; gap: 0.45rem; color: var(--pp-g400); font-family: var(--pp-font-mono); font-size: 0.66rem; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; }
    .head pp-icon { font-size: 1rem; }
    strong { font-family: var(--pp-font-display); font-size: 1.8rem; font-weight: 700; letter-spacing: -0.03em; color: var(--pp-ink); }
    strong.critical { color: var(--pp-critical); }
    strong.high { color: var(--pp-high); }
    strong.accent { color: var(--pp-accent-dark); }
    small { font-size: 0.78rem; color: var(--pp-g400); }
    small.accent { color: var(--pp-accent-dark); font-weight: 600; }
  `]
})
export class StatCardComponent {
  @Input() icon = 'activity';
  @Input() label = '';
  @Input() value: string | number = '';
  @Input() sub = '';
  @Input() tone: '' | 'critical' | 'high' | 'accent' = '';
  @Input() subTone: '' | 'accent' = '';
}

import { Component, Input } from '@angular/core';

/** Brand wordmark: a radar-ping "probe" glyph (inline SVG, no image asset) + "PurpleProbe" in two weights. */
@Component({
  selector: 'pp-logo',
  standalone: false,
  template: `
    <svg class="mark" [style.width.px]="iconSize" [style.height.px]="iconSize" viewBox="0 0 32 32" aria-hidden="true">
      <rect width="32" height="32" rx="9" fill="url(#pp-logo-g)" />
      <circle cx="16" cy="16" r="9.5" fill="none" stroke="#fff" stroke-opacity=".35" stroke-width="1.4" />
      <circle cx="16" cy="16" r="5" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width="1.4" />
      <path d="M16 16 L24.5 7.5" stroke="#fff" stroke-width="1.8" stroke-linecap="round" />
      <circle cx="16" cy="16" r="2" fill="#fff" />
      <circle cx="24.5" cy="7.5" r="2.6" fill="#c8f542" />
      <defs>
        <linearGradient id="pp-logo-g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="#9a74ff" />
          <stop offset="1" stop-color="#4c1fd1" />
        </linearGradient>
      </defs>
    </svg>
    <span class="word" [class.light]="light" [style.font-size.px]="fontSize">Purple<b>Probe</b></span>
  `,
  styles: [`
    :host { display: inline-flex; align-items: center; gap: 0.55rem; }
    .mark { display: block; flex: none; }
    .word { font-family: var(--pp-font-display); font-weight: 500; letter-spacing: -0.03em; color: var(--pp-ink); line-height: 1; b { font-weight: 700; } }
    .word.light { color: #fff; b { color: #c8f542; } }
  `]
})
export class LogoComponent {
  @Input() iconSize = 30;
  @Input() fontSize = 19;
  @Input() light = false;
}

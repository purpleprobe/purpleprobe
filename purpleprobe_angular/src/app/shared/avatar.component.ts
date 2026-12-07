import { ChangeDetectionStrategy, Component, Input } from '@angular/core';

const BACKDROPS = ['ede9fe', 'e0f2fe', 'dcfce7', 'fef3c7', 'fce7f3', 'e5e7eb', 'fee2e2', 'ddd6fe'];

/** DiceBear "thumbs" avatar on a seed-tinted squircle, with an initials fallback when the image fails to load. */
@Component({
  selector: 'pp-avatar',
  standalone: false,
  changeDetection: ChangeDetectionStrategy.Default,
  template: `
    @if (!failed && seed) {
      <img [src]="url" [alt]="name" loading="lazy" (error)="failed = true" />
    } @else {
      <span class="initials">{{ initials }}</span>
    }
  `,
  styles: [`
    :host { display: inline-flex; flex: none; width: var(--size, 36px); height: var(--size, 36px); border-radius: 32%; overflow: hidden; background: var(--pp-accent-tint); align-items: center; justify-content: center; box-shadow: 0 0 0 2px var(--pp-surface), 0 0 0 3px var(--pp-border); }
    img { width: 100%; height: 100%; object-fit: cover; display: block; }
    .initials { font-weight: 800; color: var(--pp-accent-dark); font-size: calc(var(--size, 36px) * 0.38); }
  `],
  host: { '[style.--size]': 'size + "px"', '[style.background-color]': '"#" + backdrop' }
})
export class AvatarComponent {
  @Input() set seed(value: string) {
    this.seedValue = value;
    this.failed = false;
  }
  get seed(): string { return this.seedValue; }
  private seedValue = '';
  @Input() name = '';
  @Input() size = 36;
  failed = false;

  get backdrop(): string {
    let hash = 0;
    for (const ch of this.seed ?? '') hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
    return BACKDROPS[hash % BACKDROPS.length];
  }

  get url(): string {
    return `https://api.dicebear.com/9.x/thumbs/svg?seed=${encodeURIComponent(this.seed)}&backgroundColor=${this.backdrop}&radius=0`;
  }

  get initials(): string {
    const parts = this.name.trim().split(/\s+/).filter(Boolean);
    return ((parts[0]?.[0] ?? '') + (parts.length > 1 ? parts[parts.length - 1][0] : '')).toUpperCase() || 'A';
  }
}

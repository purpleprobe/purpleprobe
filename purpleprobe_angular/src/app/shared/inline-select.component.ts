import { Component, ElementRef, EventEmitter, HostListener, Input, Output } from '@angular/core';

export interface SelectOption {
  value: string;
  label: string;
}

/** A compact dropdown trigger used inside filter bars and inline sentences. */
@Component({
  selector: 'pp-inline-select',
  standalone: false,
  template: `
    <button type="button" class="trigger" [class.open]="open" aria-haspopup="listbox" [attr.aria-expanded]="open" (click)="toggle()">
      <span>{{ currentLabel }}</span>
      <pp-icon name="chevron-down" />
    </button>
    @if (open) {
      <ul class="panel" role="listbox">
        @for (o of options; track o.value) {
          <li><button type="button" role="option" [class.sel]="o.value === value" [attr.aria-selected]="o.value === value" (click)="pick(o)">
            {{ o.label }} @if (o.value === value) { <pp-icon name="check" /> }
          </button></li>
        }
      </ul>
    }
  `,
  styles: [`
    :host { position: relative; display: inline-block; }
    .trigger { font: inherit; display: inline-flex; align-items: center; gap: 0.4rem; cursor: pointer; border: 1.5px solid var(--pp-border-strong); color: var(--pp-g800); font-weight: 600; font-size: 0.84rem;
      background: var(--pp-surface); padding: 0.4rem 0.8rem; border-radius: var(--pp-r-md); transition: border-color 0.12s ease;
      pp-icon { font-size: 0.75em; transition: transform 0.15s ease; color: var(--pp-g400); }
      &:hover, &.open { border-color: var(--pp-g400); }
      &.open pp-icon { transform: rotate(180deg); } }
    .panel { position: absolute; z-index: 60; top: calc(100% + 6px); left: 0; min-width: 200px; max-height: 320px; overflow-y: auto; background: var(--pp-surface); border-radius: var(--pp-r-md); box-shadow: var(--pp-shadow-pop); border: 1px solid var(--pp-border); padding: 0.35rem; }
    li button { font-size: 0.86rem; font-weight: 500; width: 100%; text-align: left; display: flex; justify-content: space-between; align-items: center; gap: 1rem; border: 0; background: none; padding: 0.55rem 0.7rem; border-radius: 8px; cursor: pointer; color: var(--pp-g800); white-space: nowrap;
      &:hover { background: var(--pp-g100); } &.sel { color: var(--pp-accent-dark); background: var(--pp-accent-tint); font-weight: 600; } }
  `]
})
export class InlineSelectComponent {
  @Input() options: SelectOption[] = [];
  @Input() value = '';
  @Output() valueChange = new EventEmitter<string>();
  open = false;

  constructor(private host: ElementRef<HTMLElement>) {}

  get currentLabel(): string {
    return this.options.find(o => o.value === this.value)?.label ?? this.options[0]?.label ?? '';
  }

  toggle(): void {
    this.open = !this.open;
  }

  pick(option: SelectOption): void {
    this.open = false;
    if (option.value !== this.value) {
      this.valueChange.emit(option.value);
    }
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: Event): void {
    if (this.open && !this.host.nativeElement.contains(event.target as Node)) {
      this.open = false;
    }
  }

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.open = false;
  }
}

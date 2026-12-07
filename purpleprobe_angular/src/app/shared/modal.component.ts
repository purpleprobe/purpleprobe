import { Component, EventEmitter, HostListener, Input, Output } from '@angular/core';

/** Generic dialog: backdrop, panel, Esc / backdrop click to close. Content is projected. */
@Component({
  selector: 'pp-modal',
  standalone: false,
  template: `
    <div class="backdrop" (click)="close.emit()">
      <div class="panel" [class.danger]="danger" role="dialog" aria-modal="true" [attr.aria-label]="title" (click)="$event.stopPropagation()">
        @if (title) {
          <header>
            <h3>{{ title }}</h3>
            <button type="button" class="x" aria-label="Close" (click)="close.emit()"><pp-icon name="x" /></button>
          </header>
        }
        <ng-content />
      </div>
    </div>
  `,
  styles: [`
    .backdrop { position: fixed; inset: 0; z-index: 200; background: rgba(18, 15, 31, 0.5); backdrop-filter: blur(3px); display: grid; place-items: center; padding: 1rem; animation: fade 0.15s ease; }
    .panel { width: min(480px, 100%); max-height: 90vh; overflow: auto; background: var(--pp-surface); border-radius: var(--pp-r-lg); padding: 1.4rem; box-shadow: var(--pp-shadow-pop); animation: pop 0.18s ease; }
    .panel.danger { border: 2px solid rgba(239, 68, 68, 0.3); }
    .panel.danger header { border-bottom: 1px solid rgba(239, 68, 68, 0.2); padding-bottom: 0.8rem; }
    .panel.danger h3 { color: #ef4444; }
    header { display: flex; align-items: center; justify-content: space-between; gap: 1rem; margin-bottom: 0.9rem; }
    h3 { font-size: 1.1rem; }
    .x { border: 0; background: var(--pp-g100); width: 32px; height: 32px; border-radius: 50%; cursor: pointer; display: grid; place-items: center; font-size: 1.05rem; &:hover { background: var(--pp-g150); } }
    @keyframes fade { from { opacity: 0; } }
    @keyframes pop { from { opacity: 0; transform: translateY(10px) scale(0.98); } }
  `]
})
export class ModalComponent {
  @Input() title = '';
  @Input() danger = false;
  @Output() close = new EventEmitter<void>();

  @HostListener('document:keydown.escape')
  onEscape(): void {
    this.close.emit();
  }
}

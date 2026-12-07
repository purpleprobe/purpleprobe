import { Component } from '@angular/core';
import { ConfirmService } from '../core/confirm.service';
import { ToastService } from '../core/toast.service';

@Component({
  selector: 'pp-overlays',
  standalone: false,
  template: `
    @if (confirm.current; as c) {
      <pp-modal [title]="c.title" (close)="confirm.answer(false)">
        <p class="msg">{{ c.message }}</p>
        <div class="actions">
          <button type="button" class="pp-btn pp-btn-ghost" (click)="confirm.answer(false)">Cancel</button>
          <button type="button" class="pp-btn" [class.pp-btn-primary]="!c.danger" [class.pp-btn-danger]="c.danger" (click)="confirm.answer(true)">{{ c.confirmLabel || 'Confirm' }}</button>
        </div>
      </pp-modal>
    }
    <div class="toasts" aria-live="polite">
      @for (t of toast.toasts; track t.id) {
        <div class="toast" [class]="t.kind" role="status" (click)="toast.dismiss(t.id)">
          <pp-icon [name]="t.kind === 'success' ? 'circle-check' : t.kind === 'error' ? 'alert' : 'info'" />
          <span>{{ t.text }}</span>
        </div>
      }
    </div>
  `,
  styles: [`
    .msg { color: var(--pp-g600); line-height: 1.6; }
    .actions { display: flex; justify-content: flex-end; gap: 0.6rem; margin-top: 1.3rem; }
    .toasts { position: fixed; right: 1.2rem; bottom: 1.2rem; z-index: 300; display: grid; gap: 0.6rem; width: min(380px, calc(100vw - 2.4rem)); }
    .toast { display: flex; gap: 0.6rem; align-items: center; padding: 0.8rem 1rem; border-radius: var(--pp-r-md); background: var(--pp-solid); color: var(--pp-solid-fg); box-shadow: var(--pp-shadow-md); font-size: 0.88rem; cursor: pointer; animation: slide 0.2s ease;
      pp-icon { font-size: 1.1rem; flex: none; }
      &.success pp-icon { color: #5ee08e; }
      &.error { background: var(--pp-critical); } }
    @keyframes slide { from { opacity: 0; transform: translateY(10px); } }
  `]
})
export class OverlaysComponent {
  constructor(public confirm: ConfirmService, public toast: ToastService) {}
}

import { Component, Input } from '@angular/core';

export type PillStatus = 'running' | 'paused' | 'done' | 'queued' | 'error' | 'confirmed' | 'pending' | 'ignored' | 'fixed' | 'approved' | 'denied' | 'connected' | 'disconnected' | 'idle' | 'thinking';

const CLASS_MAP: Record<PillStatus, string> = {
  running: 'running', connected: 'running', thinking: 'running',
  paused: 'paused', pending: 'paused',
  done: 'done', confirmed: 'done', fixed: 'done', approved: 'done',
  queued: 'queued', ignored: 'queued', disconnected: 'queued', idle: 'queued',
  error: 'error', denied: 'error'
};

const LABEL_MAP: Record<PillStatus, string> = {
  running: 'Running', paused: 'Paused', done: 'Done', queued: 'Queued', error: 'Error',
  confirmed: 'Confirmed', pending: 'Pending', ignored: 'Ignored', fixed: 'Fixed',
  approved: 'Approved', denied: 'Denied', connected: 'Connected', disconnected: 'Disconnected',
  idle: 'Idle', thinking: 'Thinking'
};

/** A coloured dot + label, e.g. "\u25cf Running" / "\u25cf Pending" - used for task, finding, approval and MCP status. */
@Component({
  selector: 'pp-status',
  standalone: false,
  template: `<span class="pp-dot-status" [class]="cssClass" [class.live]="live">{{ label }}</span>`
})
export class StatusPillComponent {
  @Input() status: PillStatus = 'queued';
  /** Pulses the dot - use for a status that is actively changing right now (a running task, a live worker). */
  @Input() live = false;

  get cssClass(): string {
    return CLASS_MAP[this.status] ?? 'queued';
  }

  get label(): string {
    return LABEL_MAP[this.status] ?? this.status;
  }
}

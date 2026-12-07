import { Injectable } from '@angular/core';

export interface ConfirmOptions {
  title: string;
  message: string;
  confirmLabel?: string;
  danger?: boolean;
}

@Injectable({ providedIn: 'root' })
export class ConfirmService {
  current: (ConfirmOptions & { resolve: (ok: boolean) => void }) | null = null;

  ask(options: ConfirmOptions): Promise<boolean> {
    return new Promise(resolve => {
      this.current = { ...options, resolve };
    });
  }

  answer(ok: boolean): void {
    this.current?.resolve(ok);
    this.current = null;
  }
}

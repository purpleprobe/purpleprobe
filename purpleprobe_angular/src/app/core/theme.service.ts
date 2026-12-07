import { DOCUMENT } from '@angular/common';
import { Inject, Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';
import { StorageService } from './storage.service';

export type ThemeName = 'light' | 'dark';

const THEME_KEY = 'pp-theme';

/** Light/dark toggle, persisted locally and applied as `data-theme` on <html> (see theme/variables.scss). */
@Injectable({ providedIn: 'root' })
export class ThemeService {
  private readonly themeSubject = new BehaviorSubject<ThemeName>('light');
  readonly theme$ = this.themeSubject.asObservable();

  constructor(private storage: StorageService, @Inject(DOCUMENT) private doc: Document) {
    const saved = this.storage.getSync<ThemeName>(THEME_KEY);
    const preferred = saved ?? (this.doc.defaultView?.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    this.apply(preferred);
  }

  get theme(): ThemeName {
    return this.themeSubject.value;
  }

  toggle(): void {
    this.apply(this.theme === 'light' ? 'dark' : 'light');
  }

  set(theme: ThemeName): void {
    this.apply(theme);
  }

  private apply(theme: ThemeName): void {
    this.doc.documentElement.setAttribute('data-theme', theme);
    this.storage.setSync(THEME_KEY, theme);
    this.themeSubject.next(theme);
  }
}

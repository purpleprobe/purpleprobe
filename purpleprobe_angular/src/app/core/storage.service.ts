import { Injectable } from '@angular/core';

/** Thin localStorage wrapper so services don't each re-implement JSON parsing / try-catch. */
@Injectable({ providedIn: 'root' })
export class StorageService {
  getSync<T>(key: string): T | null {
    try {
      const value = localStorage.getItem(key);
      return value ? (JSON.parse(value) as T) : null;
    } catch {
      return null;
    }
  }

  setSync(key: string, value: unknown): void {
    try {
      localStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Storage can be full or blocked (private mode); the app keeps working in memory.
    }
  }

  removeSync(key: string): void {
    try {
      localStorage.removeItem(key);
    } catch {
      // ignore
    }
  }
}

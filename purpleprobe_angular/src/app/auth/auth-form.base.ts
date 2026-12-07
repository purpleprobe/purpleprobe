import { HttpErrorResponse } from '@angular/common/http';

/** Shared state for the auth forms: loading flag and a banner message, reading FastAPI's
 *  `{"detail": "..."}` error body shape (plain string, or a Pydantic validation list we join together). */
export abstract class AuthFormBase {
  loading = false;
  message = '';

  protected handleError(error: unknown): void {
    this.message = this.extractMessage(error);
    this.loading = false;
  }

  protected resetErrors(): void {
    this.message = '';
  }

  private extractMessage(error: unknown): string {
    if (error instanceof HttpErrorResponse) {
      const detail = error.error?.detail;
      if (typeof detail === 'string') return detail;
      if (Array.isArray(detail)) return detail.map(d => d.msg ?? String(d)).join(' ');
      if (error.status === 0) return "Can't reach the server right now. Check your connection and try again.";
    }
    return 'Something went wrong. Please try again.';
  }
}


import { HttpErrorResponse } from '@angular/common/http';

export interface ApiError {
  status: number;
  message: string;
  errors: Record<string, string[]>;
}

/** Normalises any HTTP failure into a message plus per-field validation errors. */
export function parseError(error: unknown): ApiError {
  if (error instanceof HttpErrorResponse) {
    if (error.status === 0) {
      return { status: 0, message: "We can't reach the server right now. Check your connection and try again.", errors: {} };
    }
    const body = (error.error ?? {}) as { message?: string; errors?: Record<string, string[] | string> };
    const errors: Record<string, string[]> = {};
    for (const [field, value] of Object.entries(body.errors ?? {})) {
      errors[field] = Array.isArray(value) ? value : [String(value)];
    }
    const first = Object.values(errors)[0]?.[0];
    return {
      status: error.status,
      message: (error.status === 422 && first) || body.message || 'Something went wrong. Please try again.',
      errors
    };
  }
  return { status: -1, message: 'Something went wrong. Please try again.', errors: {} };
}

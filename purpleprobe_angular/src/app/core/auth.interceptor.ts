import { HttpErrorResponse, HttpEvent, HttpHandler, HttpInterceptor, HttpRequest } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, catchError, switchMap, throwError } from 'rxjs';
import { environment } from '../../environments/environment';
import { AuthService } from './auth.service';

/** Adds the Bearer access token to every API call and, on a 401, tries one silent refresh before giving
 *  up and signing the operator out - so a token that merely expired mid-session doesn't bounce them to
 *  /auth/login for no reason. */
@Injectable()
export class AuthInterceptor implements HttpInterceptor {
  constructor(private auth: AuthService, private router: Router) {}

  intercept(request: HttpRequest<unknown>, next: HttpHandler): Observable<HttpEvent<unknown>> {
    if (!request.url.startsWith(environment.apiUrl)) {
      return next.handle(request);
    }

    const token = this.auth.accessToken;
    const authorised = token ? request.clone({ setHeaders: { Authorization: `Bearer ${token}` } }) : request;
    const isAuthCall = /\/auth\/(login|signup|refresh)$/.test(request.url);

    return next.handle(authorised).pipe(
      catchError((error: HttpErrorResponse) => {
        if (error.status === 401 && !isAuthCall && this.auth.refreshToken) {
          return this.auth.refresh().pipe(
            switchMap(() => {
              const retried = request.clone({ setHeaders: { Authorization: `Bearer ${this.auth.accessToken}` } });
              return next.handle(retried);
            }),
            catchError(refreshError => {
              this.auth.logout();
              this.router.navigate(['/auth/login']);
              return throwError(() => refreshError);
            })
          );
        }
        if (error.status === 401) {
          this.auth.logout();
          this.router.navigate(['/auth/login']);
        }
        return throwError(() => error);
      })
    );
  }
}

import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable, map, tap } from 'rxjs';
import { environment } from '../../environments/environment';
import { Operator, OrgAccount } from './models';
import { StorageService } from './storage.service';

const SESSION_KEY = 'pp-session';
const BASE = environment.apiUrl;

interface AuthResponse {
  accessToken: string;
  refreshToken: string;
  user: Operator;
  organization: OrgAccount;
}

interface StoredSession {
  accessToken: string;
  refreshToken: string;
}

/**
 * Real multi-tenant auth against purpleprobe_backend. Signup creates a new Organization (the business)
 * plus its first user in one call; any number of organizations can sign up, unlike the old local-only
 * single-operator placeholder this replaced.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly operatorSubject = new BehaviorSubject<Operator | null>(null);
  private readonly orgSubject = new BehaviorSubject<OrgAccount | null>(null);
  readonly operator$ = this.operatorSubject.asObservable();
  readonly org$ = this.orgSubject.asObservable();

  constructor(private http: HttpClient, private storage: StorageService) {
    const session = this.storage.getSync<StoredSession>(SESSION_KEY);
    if (session?.accessToken) {
      // Deferred to a microtask: AuthInterceptor's constructor also injects AuthService, so calling
      // http.get() synchronously in here (while AuthService is still mid-construction) makes Angular's DI
      // resolve AuthService a second time for the interceptor and throw a circular-dependency error - which
      // RxJS quietly routes to the subscribe `error` callback below (clearSession()), with no XHR ever sent
      // and nothing logged. Queuing this for the next microtask lets the constructor finish first.
      queueMicrotask(() => this.refreshMe().subscribe({ error: () => this.clearSession() }));
    }
  }

  get operator(): Operator | null {
    return this.operatorSubject.value;
  }

  get accessToken(): string | null {
    return this.storage.getSync<StoredSession>(SESSION_KEY)?.accessToken ?? null;
  }

  get refreshToken(): string | null {
    return this.storage.getSync<StoredSession>(SESSION_KEY)?.refreshToken ?? null;
  }

  isLoggedIn(): boolean {
    return !!this.accessToken;
  }

  signup(payload: { orgName: string; name: string; email: string; password: string }): Observable<Operator> {
    return this.http.post<AuthResponse>(`${BASE}/auth/signup`, payload).pipe(
      tap(data => this.saveSession(data)),
      map(data => data.user)
    );
  }

  login(email: string, password: string): Observable<Operator> {
    return this.http.post<AuthResponse>(`${BASE}/auth/login`, { email, password }).pipe(
      tap(data => this.saveSession(data)),
      map(data => data.user)
    );
  }

  /** Used by AuthInterceptor on a 401 to get a fresh access token without forcing a re-login. */
  refresh(): Observable<AuthResponse> {
    return this.http.post<AuthResponse>(`${BASE}/auth/refresh`, { refreshToken: this.refreshToken }).pipe(
      tap(data => this.saveSession(data))
    );
  }

  refreshMe(): Observable<{ user: Operator; organization: OrgAccount }> {
    return this.http.get<{ user: Operator; organization: OrgAccount }>(`${BASE}/auth/me`).pipe(
      tap(data => {
        this.operatorSubject.next(data.user);
        this.orgSubject.next(data.organization);
      })
    );
  }

  logout(): void {
    this.clearSession();
  }

  private saveSession(data: AuthResponse): void {
    this.storage.setSync(SESSION_KEY, { accessToken: data.accessToken, refreshToken: data.refreshToken });
    this.operatorSubject.next(data.user);
    this.orgSubject.next(data.organization);
  }

  private clearSession(): void {
    this.storage.removeSync(SESSION_KEY);
    this.operatorSubject.next(null);
    this.orgSubject.next(null);
  }
}

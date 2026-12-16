import { Injectable, Injector } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, of, throwError } from 'rxjs';
import { catchError, finalize, map, shareReplay, tap } from 'rxjs/operators';
import moment from 'moment';
import { jwtDecode } from 'jwt-decode';
import { APIService } from './api.service';
import { LocalStorageService } from 'app/services/local-storage.service';
import { AuthTokens, LoginRequest, RegisterRequest, User } from 'app/models/auth';

const AUTH_DATA_KEY = 'auth_data';
const AUTH_USER_KEY = 'auth_user';

@Injectable({
  providedIn: 'root'
})
export class AuthService extends APIService<AuthTokens, string> {
  private userInfoData: User | null = null;
  private refreshInProgress$: Observable<AuthTokens> | null = null;

  constructor(
    protected override injector: Injector,
    private localStorage: LocalStorageService,
    private router: Router
  ) {
    super(injector, 'auth');
  }

  login(credentials: LoginRequest): Observable<AuthTokens> {
    return this.httpClient.post<AuthTokens>(`${this.END_POINT}/login`, credentials).pipe(
      tap((tokens) => this.storeTokens(tokens))
    );
  }

  register(payload: RegisterRequest): Observable<AuthTokens> {
    return this.httpClient.post<AuthTokens>(`${this.END_POINT}/register`, payload).pipe(
      tap((tokens) => this.storeTokens(tokens))
    );
  }

  me(): Observable<User> {
    return this.httpClient.get<User>(`${this.END_POINT}/me`).pipe(
      tap((user) => {
        this.userInfoData = user;
        this.localStorage.set(AUTH_USER_KEY, user);
      })
    );
  }

  refreshToken(): Observable<AuthTokens> {
    const rt = this.getRefreshToken();
    if (!rt) {
      return throwError(() => new Error('Refresh token unavailable'));
    }

    if (this.refreshInProgress$) {
      return this.refreshInProgress$;
    }

    this.refreshInProgress$ = this.httpClient
      .post<AuthTokens>(`${this.END_POINT}/refresh`, { refresh_token: rt })
      .pipe(
        map((newTokens) => {
          const merged: AuthTokens = {
            ...newTokens,
            refresh_token: newTokens.refresh_token || rt
          };
          this.storeTokens(merged);
          return merged;
        }),
        shareReplay({ bufferSize: 1, refCount: true }),
        finalize(() => {
          this.refreshInProgress$ = null;
        })
      );

    return this.refreshInProgress$;
  }

  storeTokens(tokens: AuthTokens): void {
    const current = (this.localStorage.get(AUTH_DATA_KEY) || {}) as Partial<AuthTokens>;
    const refreshToken = tokens.refresh_token || current.refresh_token;
    this.localStorage.set(AUTH_DATA_KEY, {
      ...current,
      ...tokens,
      refresh_token: refreshToken,
      created_on: moment().toISOString()
    });
    if (tokens.user) {
      this.userInfoData = tokens.user;
      this.localStorage.set(AUTH_USER_KEY, tokens.user);
    }
  }

  resetTokens(): void {
    this.userInfoData = null;
    this.localStorage.remove(AUTH_DATA_KEY);
    this.localStorage.remove(AUTH_USER_KEY);
    this.localStorage.remove('selected_space');
  }

  getAccessToken(): string | null {
    const data = this.localStorage.get(AUTH_DATA_KEY) as AuthTokens | null;
    return data?.access_token || null;
  }

  getRefreshToken(): string | null {
    const data = this.localStorage.get(AUTH_DATA_KEY) as AuthTokens | null;
    return data?.refresh_token || null;
  }

  isTokenExpired(token?: string, offsetSeconds = 30): boolean {
    const t = token || this.getAccessToken();
    if (!t) return true;
    try {
      const decoded = jwtDecode<{ exp?: number }>(t);
      if (decoded?.exp) {
        const now = Math.floor(Date.now() / 1000);
        return decoded.exp <= now + offsetSeconds;
      }
      return false;
    } catch {
      return true;
    }
  }

  hasValidRefreshToken(): boolean {
    const rt = this.getRefreshToken();
    if (!rt) return false;
    try {
      const decoded = jwtDecode<{ exp?: number }>(rt);
      if (decoded?.exp) {
        const now = Math.floor(Date.now() / 1000);
        return decoded.exp > now;
      }
      return true;
    } catch {
      return false;
    }
  }

  isAuthenticated(): boolean {
    const token = this.getAccessToken();
    if (!token) return false;
    return !this.isTokenExpired(token, 0);
  }

  get currentUser(): User | undefined {
    return this.userInfoData || (this.localStorage.get(AUTH_USER_KEY) as User) || undefined;
  }

  hasAnyAuthority(required: string[]): boolean {
    if (!required || required.length === 0) return true;
    const user = this.currentUser;
    const token = this.getAccessToken();
    const authorities = new Set<string>(user?.authorities || []);
    if (user?.role) {
      authorities.add(user.role);
    }
    if (token) {
      try {
        const decoded = jwtDecode<{ authorities?: string[]; role?: string }>(token);
        (decoded.authorities || []).forEach((a) => authorities.add(a));
        if (decoded.role) authorities.add(decoded.role);
      } catch {
        // ignore decode error
      }
    }
    if (authorities.has('superuser')) return true;
    return required.some((auth) => authorities.has(auth));
  }

  redirectToLogin(): void {
    this.router.navigate(['/login']);
  }

  logout(): void {
    const token = this.getAccessToken();
    if (token) {
      this.httpClient
        .post(`${this.END_POINT}/logout`, {})
        .pipe(catchError(() => of(null)))
        .subscribe();
    }
    this.resetTokens();
    this.redirectToLogin();
  }
}

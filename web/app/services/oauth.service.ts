import { Injectable, Injector } from '@angular/core';
import { APIService } from './api.service';
import { Observable, of, throwError } from 'rxjs';
import { map, catchError, finalize, shareReplay, switchMap } from 'rxjs/operators';
import { HttpHeaders, HttpParams } from '@angular/common/http';
import { Router } from '@angular/router';
import moment from 'moment';
import { jwtDecode } from 'jwt-decode';
import { LocalStorageService } from './localstorage.service';
import { OIDCConfig, OIDCToken, User } from '../models/oauth';



@Injectable({
    providedIn: 'root'
})
export class OAuthService extends APIService<OIDCToken, string> {

    userInfoData: any = null;
    oidcConfig: OIDCConfig | null = null;


    constructor(
        protected override injector: Injector,
        private localStorage: LocalStorageService,
        private router: Router
    ) {
        super(injector, 'oauth');
        const cached = this.localStorage.get('oidc_config') as OIDCConfig;
        if (cached && cached.url) {
            this.oidcConfig = cached;
        }
    }

    loadConfig(): Observable<OIDCConfig | null> {
        return this.httpClient.get<any>(`${this.END_POINT}/config`).pipe(
            map(res => {
                const cfg: OIDCConfig = res?.data || res;
                if (cfg && cfg.url) {
                    this.localStorage.set('oidc_config', cfg);
                    this.oidcConfig = cfg;
                }
                return cfg;
            }),
            catchError(err => {
                console.error('Falha ao carregar configuração OIDC do Keycloak:', err);
                const cached = this.localStorage.get('oidc_config') as OIDCConfig;
                if (cached && cached.url) {
                    this.oidcConfig = cached;
                    return of(cached);
                }
                return of(null);
            })
        );
    }

    getCallbackUrl(): string {
        return typeof document !== 'undefined' && document.baseURI
            ? new URL('callback', document.baseURI).href
            : `${window.location.origin}/callback`;
    }

    redirectToKeycloakLogin(redirectUri?: string): void {
        if (!this.oidcConfig) {
            console.error('Configuração OIDC não encontrada ou ainda não carregada.');
            return;
        }
        const redirect = redirectUri || this.getCallbackUrl();
        const params = new URLSearchParams({
            client_id: this.oidcConfig?.client_id || '',
            redirect_uri: redirect,
            response_type: 'code',
            scope: 'openid profile email offline_access'
        });
        const baseAuth = `${this.oidcConfig.url}/protocol/openid-connect/auth`;
        window.location.href = `${baseAuth}?${params.toString()}`;
    }

    redirectToKeycloakLogout(postLogoutRedirectUri?: string): void {
        if (!this.oidcConfig) {
            return;
        }
        const defaultPostLogout = typeof document !== 'undefined' && document.baseURI
            ? document.baseURI
            : `${window.location.origin}`;
        const postLogout = postLogoutRedirectUri || defaultPostLogout;
        const params = new URLSearchParams({
            client_id: this.oidcConfig?.client_id || '',
            post_logout_redirect_uri: postLogout
        });
        const baseLogout = `${this.oidcConfig.url}/protocol/openid-connect/logout`;
        window.location.href = `${baseLogout}?${params.toString()}`;
    }

    storeTokens(token: OIDCToken) {
        const currentOidc = (this.localStorage.get('oidc_data') || {}) as any;
        const refreshToken = token.refresh_token || currentOidc.refresh_token;
        this.localStorage.set('oidc_data', Object.assign({}, currentOidc, token, {
            'refresh_token': refreshToken,
            'created_on': moment().toISOString()
        }));
    }

    resetTokens() {
        this.userInfoData = null;
        this.localStorage.remove('oidc_data');
        this.localStorage.remove('oidc_user');
    }

    getAccessToken(): string | null {
        const oidc = (this.localStorage.get('oidc_data')) as OIDCToken;
        if (oidc && oidc.access_token) {
            return oidc.access_token;
        }
        return null;
    }

    getRefreshToken(): string | null {
        const oidc = (this.localStorage.get('oidc_data')) as OIDCToken;
        return oidc?.refresh_token || null;
    }

    isTokenExpired(token?: string, offsetSeconds: number = 30): boolean {
        const t = token || this.getAccessToken();
        if (!t) return true;
        try {
            const decoded = jwtDecode(t) as any;
            if (decoded && decoded.exp) {
                const now = Math.floor(Date.now() / 1000);
                return decoded.exp <= (now + offsetSeconds);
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
            const decoded = jwtDecode(rt) as any;
            if (decoded && decoded.exp) {
                const now = Math.floor(Date.now() / 1000);
                return decoded.exp > now;
            }
            return true;
        } catch {
            return true;
        }
    }

    isAuthenticated(): boolean {
        const token = this.getAccessToken();
        if (!token) {
            return false;
        }
        try {
            const decoded = jwtDecode(token) as any;
            if (decoded && decoded.exp) {
                const now = Math.floor(Date.now() / 1000);
                return decoded.exp > now;
            }
            return true;
        } catch {
            return false;
        }
    }


    private refreshInProgress$: Observable<OIDCToken> | null = null;

    refreshToken(): Observable<OIDCToken> {
        const rt = this.getRefreshToken();
        if (!rt) {
            return throwError(() => new Error('Refresh token não disponível'));
        }

        if (this.refreshInProgress$) {
            return this.refreshInProgress$;
        }

        if (!this.oidcConfig) {
            const cached = this.localStorage.get('oidc_config') as OIDCConfig;
            if (cached && cached.url) {
                this.oidcConfig = cached;
            } else {
                return this.loadConfig().pipe(
                    switchMap(cfg => {
                        if (!cfg) {
                            return throwError(() => new Error('Configuração OIDC indisponível'));
                        }
                        return this.refreshToken();
                    })
                );
            }
        }

        if (!this.oidcConfig?.url) {
            return throwError(() => new Error('Token endpoint OIDC não configurado'));
        }

        const tokenUrl = `${this.oidcConfig.url}/protocol/openid-connect/token`;

        const body = new HttpParams()
            .set('grant_type', 'refresh_token')
            .set('client_id', this.oidcConfig?.client_id || '')
            .set('refresh_token', rt);

        const headers = new HttpHeaders({
            'Content-Type': 'application/x-www-form-urlencoded'
        });

        this.refreshInProgress$ = this.httpClient.post<OIDCToken>(
            tokenUrl,
            body.toString(),
            { headers }
        ).pipe(
            map((newTokens: OIDCToken) => {
                const mergedTokens: OIDCToken = {
                    ...newTokens,
                    refresh_token: newTokens.refresh_token || rt
                };
                this.storeTokens(mergedTokens);
                return mergedTokens;
            }),
            shareReplay({ bufferSize: 1, refCount: true }),
            finalize(() => {
                this.refreshInProgress$ = null;
            })
        );

        return this.refreshInProgress$;
    }

    authorizeCode(codeOrProvider: string, codeOrRedirect?: string, redirectUri?: string): Observable<OIDCToken> {
        let code = codeOrProvider;
        let redirect = codeOrRedirect;
        if (redirectUri !== undefined) {
            code = codeOrRedirect!;
            redirect = redirectUri;
        }
        let params = new HttpParams().set('code', code);
        if (redirect) {
            params = params.set('redirect_uri', redirect);
        }
        return this.httpClient.get<any>(`${this.END_POINT}/callback`, { params });
    }

    get currentUser(): User | undefined {
        return this.userInfoData || (this.localStorage.get('oidc_user') as User) || undefined;
    }

    userInfo(): Observable<User> {
        const token = this.getAccessToken();
        if (!token) {
            return throwError(() => new Error('Access token não disponível'));
        }

        if (!this.oidcConfig) {
            const cached = this.localStorage.get('oidc_config') as OIDCConfig;
            if (cached && cached.url) {
                this.oidcConfig = cached;
            } else {
                return this.loadConfig().pipe(
                    switchMap(cfg => {
                        if (!cfg) {
                            return throwError(() => new Error('Configuração OIDC indisponível'));
                        }
                        return this.userInfo();
                    })
                );
            }
        }

        if (!this.oidcConfig?.url) {
            return throwError(() => new Error('UserInfo endpoint OIDC não configurado'));
        }

        const userInfoUrl = `${this.oidcConfig.url}/protocol/openid-connect/userinfo`;

        const headers = new HttpHeaders({
            'Authorization': `Bearer ${token}`
        });

        return this.httpClient.get<any>(userInfoUrl, { headers }).pipe(
            map(res => {
                const raw = res?.data || res;
                const user: User = {
                    id: raw.sub || raw.id,
                    sub: raw.sub,
                    email: raw.email,
                    name: raw.name || `${raw.given_name || ''} ${raw.family_name || ''}`.trim() || raw.preferred_username || raw.username || '',
                    firstName: raw.given_name || raw.firstName || raw.name?.split(' ')[0] || '',
                    lastName: raw.family_name || raw.lastName || raw.name?.split(' ').slice(1).join(' ') || '',
                    given_name: raw.given_name || raw.firstName || '',
                    family_name: raw.family_name || raw.lastName || '',
                    username: raw.preferred_username || raw.username || raw.email,
                    preferred_username: raw.preferred_username,
                    email_verified: !!raw.email_verified,
                    role: raw.role
                };
                this.userInfoData = user;
                this.localStorage.set('oidc_user', user);
                return user;
            }),
            catchError(err => {
                this.redirectToKeycloakLogin();
                throw err;
            })
        );
    }

    logout(): void {
        this.resetTokens();
        this.localStorage.clear();
        this.redirectToKeycloakLogout();
    }

    isActive(): Observable<any> {
        return this.httpClient.get<any>(`${this.END_POINT}/is_active`);
    }

    activate(body: any = {}): Observable<any> {
        return this.httpClient.post<any>(`${this.END_POINT}/activate`, body);
    }
}
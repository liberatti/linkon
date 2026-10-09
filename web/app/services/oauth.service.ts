import { Injectable, Injector } from '@angular/core';
import { APIService } from './api.service';
import { Observable, of, throwError } from 'rxjs';
import { map, catchError, finalize, shareReplay } from 'rxjs/operators';
import { HttpHeaders, HttpParams } from '@angular/common/http';
import { Router } from '@angular/router';
import moment from 'moment';
import { jwtDecode } from 'jwt-decode';
import { LocalStorageService } from './localstorage.service';
import { OIDCConfig, OIDCToken } from '../models/oauth';
import { User } from '../models/user';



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
        if (cached && cached.url && cached.realm) {
            this.oidcConfig = cached;
        }
    }

    loadConfig(): Observable<OIDCConfig | null> {
        return this.httpClient.get<any>(`${this.END_POINT}/config`).pipe(
            map(res => {
                const cfg: OIDCConfig = res?.data || res;
                if (cfg && cfg.url && cfg.realm) {
                    this.localStorage.set('oidc_config', cfg);
                    this.oidcConfig = cfg;
                }
                return cfg;
            }),
            catchError(err => {
                console.error('Falha ao carregar configuração OIDC do Keycloak:', err);
                const cached = this.localStorage.get('oidc_config') as OIDCConfig;
                if (cached && cached.url && cached.realm) {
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

    getKeycloakAuthUrl(redirectUri?: string): string {
        if (!this.oidcConfig) {
            console.error('Configuração OIDC não encontrada ou ainda não carregada.');
            return '';
        }
        const redirect = redirectUri || this.getCallbackUrl();
        const params = new URLSearchParams({
            client_id: this.oidcConfig?.client_id || '',
            redirect_uri: redirect,
            response_type: 'code',
            scope: 'openid profile email offline_access'
        });
        const baseAuth = this.oidcConfig?.auth_endpoint || `${this.oidcConfig?.url}/realms/${this.oidcConfig?.realm}/protocol/openid-connect/auth`;
        return `${baseAuth}?${params.toString()}`;
    }

    redirectToKeycloakLogin(redirectUri?: string): void {
        const url = this.getKeycloakAuthUrl(redirectUri);
        if (url) {
            window.location.href = url;
        }
    }

    getKeycloakLogoutUrl(postLogoutRedirectUri?: string): string {
        if (!this.oidcConfig) {
            return '';
        }
        const defaultPostLogout = typeof document !== 'undefined' && document.baseURI
            ? document.baseURI
            : `${window.location.origin}`;
        const postLogout = postLogoutRedirectUri || defaultPostLogout;
        const params = new URLSearchParams({
            client_id: this.oidcConfig?.client_id || '',
            post_logout_redirect_uri: postLogout
        });
        const baseLogout = this.oidcConfig?.end_session_endpoint || `${this.oidcConfig?.url}/realms/${this.oidcConfig?.realm}/protocol/openid-connect/logout`;
        return `${baseLogout}?${params.toString()}`;
    }

    redirectToKeycloakLogout(postLogoutRedirectUri?: string): void {
        const url = this.getKeycloakLogoutUrl(postLogoutRedirectUri);
        if (url) {
            window.location.href = url;
        }
    }

    storeTokens(token: OIDCToken) {
        const payload = jwtDecode(token.access_token) as any;
        const role = payload?.profile?.role || payload?.role || 'viewer';
        const currentOidc = (this.localStorage.get('oidc_data') || {}) as any;
        const refreshToken = token.refresh_token || currentOidc.refresh_token;
        this.localStorage.set('oidc_data', Object.assign({}, currentOidc, token, {
            'refresh_token': refreshToken,
            'created_on': moment().toISOString(),
            'role': role
        }));

        const user = payload?.profile || payload;
        if (user) {
            this.userInfoData = user;
            this.localStorage.set('oidc_user', user);
        }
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

        const payload = {
            grant_type: 'refresh_token',
            refresh_token: rt
        };

        const headers = new HttpHeaders({
            'Refresh-Token': rt
        });

        this.refreshInProgress$ = this.httpClient.post<OIDCToken>(
            `${this.END_POINT}/token`,
            payload,
            { headers }
        ).pipe(
            map((newTokens: OIDCToken) => {
                this.storeTokens(newTokens);
                return newTokens;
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

    isRole(role: string): boolean {
        const ui = this.userInfo();
        if (ui) {
            return ui.role === role;
        }
        return false;
    }

    userInfo(): User | undefined {
        if (!this.userInfoData) {
            const cachedUser = this.localStorage.get('oidc_user') as User;
            if (cachedUser) {
                this.userInfoData = cachedUser;
                return this.userInfoData;
            }

            const oidc = (this.localStorage.get('oidc_data')) as OIDCToken;
            if (!oidc) {
                return undefined;
            }

            try {
                const u = jwtDecode(oidc.access_token) as any;
                this.userInfoData = u.profile || u;
                if (this.userInfoData) {
                    this.localStorage.set('oidc_user', this.userInfoData);
                }
                return this.userInfoData;
            } catch {
                return undefined;
            }
        } else {
            return this.userInfoData;
        }
    }

    login(data: User): Observable<OIDCToken> {
        return this.httpClient.post<OIDCToken>(this.END_POINT + "/login", data);
    }

    logout(): void {
        this.resetTokens();
        this.localStorage.clear();
        this.redirectToKeycloakLogout();
    }
}
import { HttpErrorResponse, HttpInterceptorFn, HttpRequest } from '@angular/common/http';
import { catchError, of, switchMap, throwError } from 'rxjs';
import { inject, NgZone } from '@angular/core';

import { APIErrorResponse } from '../models/shared';
import { OIDCToken } from '../models/oauth';
import { OAuthService } from '../services/oauth.service';
import { NotificationService } from '../services/notification.service';

function isAuthEndpoint(url: string): boolean {
    return (
        url.includes('oauth/config') ||
        url.includes('oauth/callback') ||
        url.includes('protocol/openid-connect/token') ||
        url.includes('protocol/openid-connect/userinfo')
    );
}

function isStaticAsset(url: string): boolean {
    return (
        url.includes('/assets/') ||
        url.includes('/i18n/') ||
        url.endsWith('.json') ||
        url.endsWith('.svg') ||
        url.endsWith('.png') ||
        url.endsWith('.ico')
    );
}

function attachTokenAndHeaders(req: HttpRequest<any>, token: string | null): HttpRequest<any> {
    let cloned = req;
    if (token) {
        cloned = cloned.clone({
            headers: cloned.headers.set('Authorization', `Bearer ${token}`)
        });
    }
    if (cloned.body && !cloned.headers.has('Content-Type') && !(cloned.body instanceof FormData)) {
        cloned = cloned.clone({
            headers: cloned.headers.set('Content-Type', 'application/json')
        });
    }
    return cloned;
}

export const JwtInterceptor: HttpInterceptorFn = (req, next) => {
    const ngZone = inject(NgZone);
    const authService = inject(OAuthService);
    const notificationService = inject(NotificationService);

    // Completely bypass static assets (translations, icons, images)
    if (isStaticAsset(req.url)) {
        return next(req);
    }

    // Bypass auth handling for login, token refresh and public metadata endpoints
    if (isAuthEndpoint(req.url)) {
        let authReq = req;
        if (req.body && !req.headers.has('Content-Type') && !(req.body instanceof FormData)) {
            authReq = authReq.clone({
                headers: authReq.headers.set('Content-Type', 'application/json')
            });
        }
        return next(authReq);
    }

    function isAPIErrorResponse(error: any): error is APIErrorResponse {
        return (
            typeof error?.error?.code === 'number' &&
            typeof error?.error?.message === 'string' &&
            typeof error?.error?.method === 'string' &&
            typeof error?.error?.url === 'string'
        );
    }

    // Proactive in-flight token renewal:
    // If access_token is expired or will expire in the next 30s, and a valid refresh_token exists,
    // renew during the flight before sending the request to eliminate unnecessary 401s.
    if (authService.hasValidRefreshToken() && authService.isTokenExpired(undefined, 30)) {
        return authService.refreshToken().pipe(
            catchError((refreshErr: any) => {
                // If proactive refresh fails but access_token is still technically valid,
                // continue using current token instead of aborting in-flight calls
                if (!authService.isTokenExpired(undefined, 0)) {
                    return of(null);
                }
                ngZone.run(() => {
                    authService.redirectToKeycloakLogin();
                });
                return throwError(() => refreshErr);
            }),
            switchMap((newTokens: OIDCToken | null) => {
                const tokenToUse = newTokens?.access_token || authService.getAccessToken();
                const renewedReq = attachTokenAndHeaders(req, tokenToUse);
                return next(renewedReq);
            })
        );
    }

    const currentToken = authService.getAccessToken();
    const authReq = attachTokenAndHeaders(req, currentToken);

    return next(authReq).pipe(
        catchError((err: any) => {
            if (err instanceof HttpErrorResponse) {
                // Reactive in-flight token renewal on 401 or 403
                if ((err.status === 401 || err.status === 403) && !isAuthEndpoint(req.url)) {
                    if (authService.hasValidRefreshToken()) {
                        return authService.refreshToken().pipe(
                            catchError((refreshError: any) => {
                                ngZone.run(() => {
                                    authService.redirectToKeycloakLogin();
                                });
                                return throwError(() => new Error('Falha ao renovar access_token com refresh_token'));
                            }),
                            switchMap((newTokens: OIDCToken) => {
                                const retriedRequest = attachTokenAndHeaders(req, newTokens.access_token);
                                return next(retriedRequest);
                            })
                        );
                    } else {
                        ngZone.run(() => {
                            authService.redirectToKeycloakLogin();
                        });
                        return throwError(() => err);
                    }
                } else {
                    if (isAPIErrorResponse(err)) {
                        notificationService.openSnackBar('[' + err.error.code + '] ' + err.error.message);
                    } else {
                        console.error('Unknown error:', { status: err.status, message: err.message });
                    }
                }
            } else {
                console.error('An error occurred:', err);
            }
            return throwError(() => err);
        })
    );
};


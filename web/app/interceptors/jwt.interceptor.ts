import { HttpErrorResponse, HttpInterceptorFn, HttpRequest, HttpResponse } from '@angular/common/http';
import { inject, NgZone } from '@angular/core';
import { catchError, of, switchMap, tap, throwError } from 'rxjs';
import { APIErrorResponse } from 'app/models/shared';
import { AuthTokens } from 'app/models/auth';
import { AuthService } from 'app/services/auth.service';
import { ConfigService } from 'app/services/config.service';
import { NotificationService } from 'app/services/notification.service';

function isAuthEndpoint(url: string): boolean {
  return (
    url.includes('auth/login') ||
    url.includes('auth/register') ||
    url.includes('auth/refresh')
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
  const authService = inject(AuthService);
  const configService = inject(ConfigService);
  const notificationService = inject(NotificationService);

  const isTrackedMutation =
    ['POST', 'PUT', 'PATCH', 'DELETE'].includes(req.method.toUpperCase()) &&
    (req.url.includes('/api/peers') ||
      req.url.includes('/api/spaces') ||
      (req.url.includes('/api/config') &&
        !req.url.includes('/api/config/apply') &&
        !req.url.includes('/api/config/import')));

  if (isStaticAsset(req.url)) {
    return next(req);
  }

  if (isAuthEndpoint(req.url)) {
    let authReq = req;
    if (req.body && !req.headers.has('Content-Type') && !(req.body instanceof FormData)) {
      authReq = authReq.clone({
        headers: authReq.headers.set('Content-Type', 'application/json')
      });
    }
    return next(authReq);
  }

  function isAPIErrorResponse(error: any): boolean {
    return (
      typeof error?.error?.code === 'number' &&
      typeof error?.error?.message === 'string'
    );
  }

  if (authService.hasValidRefreshToken() && authService.isTokenExpired(undefined, 30)) {
    return authService.refreshToken().pipe(
      catchError((refreshErr: any) => {
        if (!authService.isTokenExpired(undefined, 0)) {
          return of(null);
        }
        ngZone.run(() => {
          authService.resetTokens();
          authService.redirectToLogin();
        });
        return throwError(() => refreshErr);
      }),
      switchMap((newTokens: AuthTokens | null) => {
        const tokenToUse = newTokens?.access_token || authService.getAccessToken();
        return next(attachTokenAndHeaders(req, tokenToUse));
      })
    );
  }

  const authReq = attachTokenAndHeaders(req, authService.getAccessToken());

  return next(authReq).pipe(
    tap((event) => {
      if (isTrackedMutation && event instanceof HttpResponse && event.status >= 200 && event.status < 300) {
        configService.refreshPendingChanges();
      }
    }),
    catchError((err: any) => {
      if (err instanceof HttpErrorResponse) {
        if (err.status === 401 && !isAuthEndpoint(req.url)) {
          if (authService.hasValidRefreshToken()) {
            return authService.refreshToken().pipe(
              catchError(() => {
                ngZone.run(() => {
                  authService.resetTokens();
                  authService.redirectToLogin();
                });
                return throwError(() => err);
              }),
              switchMap((newTokens: AuthTokens) => {
                return next(attachTokenAndHeaders(req, newTokens.access_token));
              })
            );
          }
          ngZone.run(() => {
            authService.resetTokens();
            authService.redirectToLogin();
          });
          return throwError(() => err);
        }

        if (isAPIErrorResponse(err)) {
          notificationService.openErrorSnackBar({
            ...err.error,
            method: err.error.method || req.method,
            url: err.error.url || req.url
          });
        } else {
          notificationService.openErrorSnackBar({
            code: err.status || 500,
            message: err.statusText || 'Error',
            method: req.method,
            url: req.url,
            details: err.error || err.message
          });
        }
      } else {
        console.error('An error occurred:', err);
      }
      return throwError(() => err);
    })
  );
};

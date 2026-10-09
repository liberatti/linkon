import { inject } from '@angular/core';
import { CanActivateFn } from '@angular/router';
import { of } from 'rxjs';
import { map, catchError } from 'rxjs/operators';
import { OAuthService } from '../services/oauth.service';

export const authGuard: CanActivateFn = (route, state) => {
  const oauthService = inject(OAuthService);

  // If already authenticated and token has not expired, allow access immediately
  if (oauthService.isAuthenticated() && !oauthService.isTokenExpired(undefined, 0)) {
    return true;
  }

  // If access token is expired or expiring, renew in-flight using refresh_token (offline_access)
  if (oauthService.hasValidRefreshToken()) {
    return oauthService.refreshToken().pipe(
      map(tokens => {
        if (tokens && tokens.access_token) {
          return true;
        }
        oauthService.redirectToKeycloakLogin();
        return false;
      }),
      catchError(() => {
        oauthService.redirectToKeycloakLogin();
        return of(false);
      })
    );
  }

  // Redirect unauthorized user directly to Keycloak login URL
  oauthService.redirectToKeycloakLogin();
  return false;
};

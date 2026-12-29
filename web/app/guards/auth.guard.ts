import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { of } from 'rxjs';
import { catchError, map } from 'rxjs/operators';
import { AuthService } from 'app/services/auth.service';

export const authGuard: CanActivateFn = () => {
  const authService = inject(AuthService);
  const router = inject(Router);

  if (authService.isAuthenticated()) {
    return true;
  }

  if (authService.hasValidRefreshToken()) {
    return authService.refreshToken().pipe(
      map((tokens) => {
        if (tokens?.access_token) {
          return true;
        }
        return router.createUrlTree(['/login']);
      }),
      catchError(() => {
        authService.resetTokens();
        return of(router.createUrlTree(['/login']));
      })
    );
  }

  return router.createUrlTree(['/login']);
};

export const superuserGuard: CanActivateFn = () => {
  const authService = inject(AuthService);
  const router = inject(Router);

  if (authService.hasAnyAuthority(['superuser'])) {
    return true;
  }

  return router.createUrlTree(['/dashboard']);
};

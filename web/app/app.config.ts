import { ApplicationConfig, provideZoneChangeDetection, InjectionToken, provideAppInitializer, inject } from '@angular/core';
import { provideRouter } from '@angular/router';
import { routes } from './app.routes';
import { environment } from 'environments/environment';
import { provideHttpClient, withFetch, withInterceptors } from '@angular/common/http';
import { provideMomentDateAdapter } from '@angular/material-moment-adapter';
import { MatPaginatorIntl } from '@angular/material/paginator';
import { provideTranslateService } from '@ngx-translate/core';
import { provideTranslateHttpLoader } from '@ngx-translate/http-loader';
import { JwtInterceptor } from './interceptors/jwt.interceptor';
import { CustomMatPaginatorIntl } from './services/custom-paginator-intl';
import { OAuthService } from './services/oauth.service';

export const REST_API_URL = new InjectionToken<string>('REST_API_URL');
export const API_DATA_FORMAT = new InjectionToken<string>('API_DATA_FORMAT');

export const appConfig: ApplicationConfig = {
  providers: [
    provideZoneChangeDetection({ eventCoalescing: true }),
    provideMomentDateAdapter(undefined, { useUtc: true }),
    { provide: REST_API_URL, useValue: environment.apiUrl },
    { provide: API_DATA_FORMAT, useValue: environment.apiDateFormat },
    { provide: MatPaginatorIntl, useClass: CustomMatPaginatorIntl },

    // Pre-load dynamic Keycloak OIDC config from backend before router activation
    provideAppInitializer(() => {
      const oauth = inject(OAuthService);
      return oauth.loadConfig();
    }),

    provideRouter(routes),
    provideHttpClient(
      withFetch(), withInterceptors([JwtInterceptor])
    ),
    provideTranslateService({
      fallbackLang: 'pt_BR',
      lang: 'pt_BR'
    }),
    provideTranslateHttpLoader({
      prefix: './assets/i18n/',
      suffix: '.json'
    })
  ]
};
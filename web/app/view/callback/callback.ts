import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { OAuthService } from '../../services/oauth.service';
import { LocalStorageService } from 'app/services/localstorage.service';

@Component({
  selector: 'app-callback',
  standalone: true,
  imports: [
    CommonModule,
    MatProgressSpinnerModule,
    MatButtonModule,
    MatIconModule
  ],
  templateUrl: './callback.html',
  styleUrls: ['./callback.css']
})
export class CallbackComponent implements OnInit {
  isLoading = signal(true);
  errorMessage = signal<string | null>(null);

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private oauthService: OAuthService,
    private localStorageService: LocalStorageService
  ) { }

  ngOnInit(): void {
    if (this.oauthService.isAuthenticated() && !this.oauthService.isTokenExpired()) {
      this.router.navigate(['/dashboard']);
      return;
    }

    this.route.queryParams.subscribe(params => {
      const code = params['code'];
      const error = params['error'];
      const errorDescription = params['error_description'];

      if (error) {
        this.isLoading.set(false);
        this.errorMessage.set(errorDescription || `Erro de autenticação Keycloak: ${error}`);
        return;
      }

      if (!code) {
        // No code present, redirect to Keycloak login
        this.oauthService.redirectToKeycloakLogin();
        return;
      }

      const redirectUri = this.oauthService.getCallbackUrl();
      this.oauthService.authorizeCode(code, redirectUri).subscribe({
        next: (tokens: any) => {
          this.oauthService.storeTokens(tokens);
          this.oauthService.userInfo().subscribe({
            next: (u) => {
              if (u) {
                this.localStorageService.set('oidc_user', u);
              }
            },
          });
          this.router.navigate(['/dashboard']);
        },
        error: (err: any) => {
          this.isLoading.set(false);
          this.errorMessage.set(
            err.error?.message || err.error?.error || 'Falha ao validar autorização com o Keycloak.'
          );
        }
      });
    });
  }

  retryLogin(): void {
    this.oauthService.redirectToKeycloakLogin();
  }
}

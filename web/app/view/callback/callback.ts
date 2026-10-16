import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { of, switchMap, tap, catchError, EMPTY } from 'rxjs';
import { OAuthService } from '../../services/oauth.service';
import { LocalStorageService } from 'app/services/localstorage.service';
import { ProjectService } from 'app/services/project.service';
import { Project } from 'app/models/project';
import { Page } from 'app/models/shared';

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
  statusMessage = signal('Validando credenciais com Keycloak OIDC...');

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private oauthService: OAuthService,
    private projectService: ProjectService,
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
      this.statusMessage.set('Validando credenciais com Keycloak OIDC...');

      this.oauthService.authorizeCode(code, redirectUri).pipe(
        tap((tokens: any) => {
          this.oauthService.storeTokens(tokens);
          this.statusMessage.set('Inicializando espaço de trabalho...');
        }),
        switchMap(() => this.projectService.initialize().pipe(
          catchError(() => {
            this.oauthService.redirectToKeycloakLogin();
            return EMPTY;
          })
        )),
        switchMap((projectPage: Page<Project>) => {
          if (!projectPage?.metadata?.total_elements || projectPage.metadata.total_elements <= 0) {
            this.oauthService.redirectToKeycloakLogin();
            return EMPTY;
          }
          this.localStorageService.set('selected_project', projectPage.data[0]);
          this.statusMessage.set('Carregando informações do usuário...');
          return of(projectPage);
        }),
        switchMap(() => this.oauthService.userInfo().pipe(catchError(() => of(null)))),
        tap((u: any) => {
          if (u) {
            this.localStorageService.set('oidc_user', u);
          }
          this.statusMessage.set('Preparando seu painel...');
        })
      ).subscribe({
        next: () => {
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

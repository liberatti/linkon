import { Component, inject, signal, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { switchMap, catchError, of } from 'rxjs';
import { AuthService } from 'app/services/auth.service';
import { SpaceService } from 'app/services/space.service';

@Component({
  selector: 'app-register',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    RouterModule,
    MatFormFieldModule,
    MatInputModule,
    MatButtonModule,
    MatIconModule,
    MatProgressSpinnerModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './register.component.html',
  styleUrls: ['./register.component.css']
})
export class RegisterComponent implements OnInit {
  private fb = inject(FormBuilder);
  private authService = inject(AuthService);
  private spaceService = inject(SpaceService);
  private router = inject(Router);
  private translate = inject(TranslateService);

  readonly isLoading = signal(false);
  readonly hidePassword = signal(true);
  readonly errorKey = signal<string | null>(null);
  readonly currentYear = new Date().getFullYear();

  readonly form = this.fb.nonNullable.group({
    username: ['', [Validators.required, Validators.minLength(3)]],
    email: ['', [Validators.required, Validators.email]],
    first_name: [''],
    last_name: [''],
    password: ['', [Validators.required, Validators.minLength(6)]]
  });

  ngOnInit(): void {
    if (this.authService.isAuthenticated()) {
      this.router.navigate(['/dashboard']);
    }
  }

  togglePasswordVisibility(): void {
    this.hidePassword.update((v) => !v);
  }

  switchLang(lang: string): void {
    this.translate.use(lang);
  }

  onSubmit(): void {
    if (this.form.invalid || this.isLoading()) {
      this.form.markAllAsTouched();
      return;
    }

    this.isLoading.set(true);
    this.errorKey.set(null);

    const raw = this.form.getRawValue();
    this.authService
      .register({
        username: raw.username.trim(),
        email: raw.email.trim().toLowerCase(),
        password: raw.password,
        first_name: raw.first_name.trim() || undefined,
        last_name: raw.last_name.trim() || undefined
      })
      .pipe(
        switchMap(() => this.spaceService.initialize().pipe(catchError(() => of(null))))
      )
      .subscribe({
        next: () => {
          this.isLoading.set(false);
          this.router.navigate(['/dashboard']);
        },
        error: (err) => {
          this.isLoading.set(false);
          if (err?.status === 409) {
            this.errorKey.set('AUTH.ERRORS.CONFLICT');
          } else {
            this.errorKey.set('AUTH.ERRORS.GENERIC');
          }
        }
      });
  }
}

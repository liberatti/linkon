import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { ConfigService } from 'app/services/config.service';
import { AuthService } from 'app/services/auth.service';
import { NotificationService } from 'app/services/notification.service';
import { ConfigApplyDialogComponent } from 'app/shared/components/config-apply-dialog/config-apply-dialog.component';
import { ConfigExportDialogComponent } from './dialogs/config-export-dialog/config-export-dialog.component';
import { ConfigImportDialogComponent } from './dialogs/config-import-dialog/config-import-dialog.component';

@Component({
  selector: 'app-config',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatFormFieldModule,
    MatInputModule,
    MatProgressSpinnerModule,
    MatSlideToggleModule,
    MatDialogModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './config.component.html',
  styleUrls: ['./config.component.css']
})
export class ConfigComponent implements OnInit {
  private fb = inject(FormBuilder);
  private configService = inject(ConfigService);
  private authService = inject(AuthService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);
  private dialog = inject(MatDialog);

  readonly isLoading = signal<boolean>(true);
  readonly isSaving = signal<boolean>(false);
  readonly canEdit = computed(() => this.authService.hasAnyAuthority(['superuser']));

  readonly form = this.fb.nonNullable.group({
    endpoint: ['', [Validators.required]],
    public_port: [51820, [Validators.required, Validators.min(1), Validators.max(65535)]],
    listen_port: [51820, [Validators.required, Validators.min(1), Validators.max(65535)]],
    server_address: ['10.100.0.1/16', [Validators.required]],
    dns: [''],
    persistent_keepalive: [25, [Validators.required, Validators.min(0), Validators.max(65535)]],
    mtu: [1420, [Validators.min(576), Validators.max(9000)]],
    wstunnel_enabled: [false],
    wstunnel_port: [8080, [Validators.required, Validators.min(1), Validators.max(65535)]],
    wstunnel_url: [''],
    wstunnel_path_prefix: ['']
  });

  ngOnInit(): void {
    this.loadConfig();
  }

  loadConfig(): void {
    this.isLoading.set(true);
    this.configService.getConfig().subscribe({
      next: (cfg) => {
        this.form.patchValue({
          endpoint: cfg.endpoint || '',
          public_port: cfg.public_port ?? 51820,
          listen_port: cfg.listen_port ?? 51820,
          server_address: cfg.server_address || '10.100.0.1/16',
          dns: cfg.dns || '',
          persistent_keepalive: cfg.persistent_keepalive ?? 25,
          mtu: cfg.mtu ?? 1420,
          wstunnel_enabled: cfg.wstunnel_enabled ?? false,
          wstunnel_port: cfg.wstunnel_port ?? 8080,
          wstunnel_url: cfg.wstunnel_url || '',
          wstunnel_path_prefix: cfg.wstunnel_path_prefix || ''
        });
        if (!this.canEdit()) {
          this.form.disable();
        }
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
        this.notificationService.error(
          this.translate.instant('NOTIFICATIONS.ERROR_GENERIC')
        );
      }
    });
  }

  onSubmit(): void {
    if (!this.canEdit() || this.form.invalid || this.isSaving()) {
      this.form.markAllAsTouched();
      return;
    }

    this.isSaving.set(true);
    const raw = this.form.getRawValue();
    this.configService
      .updateConfig({
        endpoint: raw.endpoint.trim(),
        public_port: Number(raw.public_port),
        listen_port: Number(raw.listen_port),
        server_address: raw.server_address.trim(),
        dns: raw.dns.trim() || null,
        persistent_keepalive: Number(raw.persistent_keepalive),
        mtu: raw.mtu ? Number(raw.mtu) : null,
        wstunnel_enabled: Boolean(raw.wstunnel_enabled),
        wstunnel_port: Number(raw.wstunnel_port),
        wstunnel_url: raw.wstunnel_url.trim() || null,
        wstunnel_path_prefix: raw.wstunnel_path_prefix.trim() || null
      })
      .subscribe({
        next: () => {
          this.isSaving.set(false);
          this.notificationService.success(
            this.translate.instant('CONFIG.NOTIFICATIONS.SAVE_SUCCESS')
          );
        },
        error: () => {
          this.isSaving.set(false);
        }
      });
  }

  openApplyDialog(): void {
    if (!this.canEdit()) return;
    this.dialog.open(ConfigApplyDialogComponent, {
      width: '560px',
      maxWidth: '94vw',
      disableClose: true
    });
  }

  openExportDialog(): void {
    if (!this.canEdit()) return;
    this.dialog.open(ConfigExportDialogComponent, {
      width: '500px',
      maxWidth: '94vw'
    });
  }

  openImportDialog(): void {
    if (!this.canEdit()) return;
    const ref = this.dialog.open(ConfigImportDialogComponent, {
      width: '540px',
      maxWidth: '94vw'
    });
    ref.afterClosed().subscribe((imported) => {
      if (imported) {
        this.loadConfig();
      }
    });
  }
}

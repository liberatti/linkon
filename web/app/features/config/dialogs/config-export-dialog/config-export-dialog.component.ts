import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { ConfigExportScope, ConfigService } from 'app/services/config.service';
import { NotificationService } from 'app/services/notification.service';

@Component({
  selector: 'app-config-export-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './config-export-dialog.component.html',
  styleUrls: ['./config-export-dialog.component.css']
})
export class ConfigExportDialogComponent {
  private dialogRef = inject(MatDialogRef<ConfigExportDialogComponent>);
  private configService = inject(ConfigService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly selectedScope = signal<ConfigExportScope>('full');
  readonly isExporting = signal<boolean>(false);

  selectScope(scope: ConfigExportScope): void {
    if (this.isExporting()) return;
    this.selectedScope.set(scope);
  }

  confirmExport(): void {
    if (this.isExporting()) return;
    const scope = this.selectedScope();
    this.isExporting.set(true);
    this.dialogRef.disableClose = true;

    this.configService.exportConfig(scope).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = scope === 'basic' ? 'config-basic.json' : 'config.json';
        link.click();
        URL.revokeObjectURL(url);
        this.isExporting.set(false);
        this.dialogRef.disableClose = false;
        this.notificationService.success(
          this.translate.instant('CONFIG.NOTIFICATIONS.EXPORT_SUCCESS')
        );
        this.dialogRef.close(true);
      },
      error: () => {
        this.isExporting.set(false);
        this.dialogRef.disableClose = false;
        this.notificationService.error(
          this.translate.instant('NOTIFICATIONS.ERROR_GENERIC')
        );
      }
    });
  }

  close(): void {
    if (this.isExporting()) return;
    this.dialogRef.close(false);
  }
}

import { Component, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { ConfigExportScope, ConfigService } from 'app/services/config.service';
import { NotificationService } from 'app/services/notification.service';

export interface ImportPreviewSummary {
  scope: ConfigExportScope;
  hasConfig: boolean;
  users: number;
  spaces: number;
  peers: number;
  rules: number;
}

@Component({
  selector: 'app-config-import-dialog',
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
  templateUrl: './config-import-dialog.component.html',
  styleUrls: ['./config-import-dialog.component.css']
})
export class ConfigImportDialogComponent {
  private dialogRef = inject(MatDialogRef<ConfigImportDialogComponent>);
  private configService = inject(ConfigService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isDragging = signal<boolean>(false);
  readonly isImporting = signal<boolean>(false);
  readonly selectedFileName = signal<string | null>(null);
  readonly selectedFileSize = signal<number>(0);
  readonly parsedPayload = signal<Record<string, any> | null>(null);
  readonly parseErrorKey = signal<string | null>(null);

  readonly preview = computed<ImportPreviewSummary | null>(() => {
    const payload = this.parsedPayload();
    if (!payload) return null;
    const explicitScope = String(payload['scope'] || '').trim().toLowerCase();
    const hasEntities =
      'users' in payload ||
      'spaces' in payload ||
      'peers' in payload ||
      'rules' in payload;
    const scope: ConfigExportScope =
      explicitScope === 'basic' || (!explicitScope && !hasEntities)
        ? 'basic'
        : 'full';
    const spaces = Array.isArray(payload['spaces']) ? payload['spaces'] : [];
    const nestedPeers = spaces.reduce(
      (sum: number, s: any) => sum + (Array.isArray(s?.peers) ? s.peers.length : 0),
      0
    );
    const nestedRules = spaces.reduce(
      (sum: number, s: any) => sum + (Array.isArray(s?.rules) ? s.rules.length : 0),
      0
    );
    const topPeers = Array.isArray(payload['peers']) ? payload['peers'].length : 0;
    const topRules = Array.isArray(payload['rules']) ? payload['rules'].length : 0;
    return {
      scope,
      hasConfig: Boolean(payload['config'] && typeof payload['config'] === 'object'),
      users: Array.isArray(payload['users']) ? payload['users'].length : 0,
      spaces: spaces.length,
      peers: nestedPeers + topPeers,
      rules: nestedRules + topRules
    };
  });

  readonly isBasicScope = computed<boolean>(() => this.preview()?.scope === 'basic');

  readonly formattedFileSize = computed<string>(() => {
    const bytes = this.selectedFileSize();
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  });

  onDragOver(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    if (!this.isImporting()) {
      this.isDragging.set(true);
    }
  }

  onDragLeave(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging.set(false);
  }

  onDrop(event: DragEvent): void {
    event.preventDefault();
    event.stopPropagation();
    this.isDragging.set(false);
    if (this.isImporting()) return;
    const file = event.dataTransfer?.files?.[0];
    if (file) {
      void this.processFile(file);
    }
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement | null;
    const file = input?.files?.[0];
    if (input) input.value = '';
    if (file) {
      void this.processFile(file);
    }
  }

  clearFile(): void {
    if (this.isImporting()) return;
    this.selectedFileName.set(null);
    this.selectedFileSize.set(0);
    this.parsedPayload.set(null);
    this.parseErrorKey.set(null);
  }

  private async processFile(file: File): Promise<void> {
    this.selectedFileName.set(file.name);
    this.selectedFileSize.set(file.size);
    this.parsedPayload.set(null);
    this.parseErrorKey.set(null);

    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
        this.parseErrorKey.set('CONFIG.NOTIFICATIONS.IMPORT_INVALID_FILE');
        return;
      }
      this.parsedPayload.set(parsed as Record<string, any>);
    } catch {
      this.parseErrorKey.set('CONFIG.NOTIFICATIONS.IMPORT_INVALID_FILE');
    }
  }

  confirmImport(): void {
    const payload = this.parsedPayload();
    if (!payload || this.isImporting()) return;

    this.isImporting.set(true);
    this.dialogRef.disableClose = true;

    this.configService.importConfig(payload).subscribe({
      next: (res) => {
        this.isImporting.set(false);
        this.dialogRef.disableClose = false;
        const successKey =
          res?.scope === 'basic'
            ? 'CONFIG.NOTIFICATIONS.IMPORT_BASIC_SUCCESS'
            : 'CONFIG.NOTIFICATIONS.IMPORT_SUCCESS';
        this.notificationService.success(this.translate.instant(successKey));
        this.dialogRef.close(true);
      },
      error: () => {
        this.isImporting.set(false);
        this.dialogRef.disableClose = false;
        this.notificationService.error(
          this.translate.instant('CONFIG.NOTIFICATIONS.IMPORT_ERROR')
        );
      }
    });
  }

  close(): void {
    if (this.isImporting()) return;
    this.dialogRef.close(false);
  }
}

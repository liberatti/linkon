import { Clipboard } from '@angular/cdk/clipboard';
import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatProgressBarModule } from '@angular/material/progress-bar';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslateDirective, TranslatePipe } from '@ngx-translate/core';
import { PendingChange } from 'app/models/config';
import { ConfigService } from 'app/services/config.service';

@Component({
  selector: 'app-config-apply-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatListModule,
    MatProgressBarModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './config-apply-dialog.component.html',
  styleUrls: ['./config-apply-dialog.component.css']
})
export class ConfigApplyDialogComponent implements OnInit {
  private configService = inject(ConfigService);
  private dialogRef = inject(MatDialogRef<ConfigApplyDialogComponent>);
  private clipboard = inject(Clipboard);

  readonly loadingChanges = signal<boolean>(true);
  readonly changes = signal<PendingChange[]>([]);
  readonly isApplying = signal<boolean>(false);
  readonly applied = signal<boolean>(false);
  readonly success = signal<boolean | null>(null);
  readonly logs = signal<string[]>([]);
  readonly copiedLogs = signal<boolean>(false);

  ngOnInit(): void {
    this.loadChanges();
  }

  loadChanges(): void {
    this.loadingChanges.set(true);
    this.configService.getChanges().subscribe({
      next: (res) => {
        this.changes.set(Array.isArray(res?.data) ? res.data : []);
        this.loadingChanges.set(false);
      },
      error: () => {
        this.changes.set([]);
        this.loadingChanges.set(false);
      }
    });
  }

  runApply(): void {
    if (this.isApplying()) {
      return;
    }
    this.isApplying.set(true);
    this.applied.set(false);
    this.success.set(null);
    this.logs.set([]);
    this.copiedLogs.set(false);
    this.dialogRef.disableClose = true;

    this.configService.applyConfig().subscribe({
      next: (res) => {
        this.isApplying.set(false);
        this.applied.set(true);
        const ok = Boolean(res?.success);
        this.success.set(ok);
        this.logs.set(res?.logs || []);
        if (ok) {
          this.changes.set([]);
        }
        this.dialogRef.disableClose = false;
      },
      error: (err) => {
        this.isApplying.set(false);
        this.applied.set(true);
        this.success.set(false);
        const errLogs = err?.error?.logs;
        if (Array.isArray(errLogs) && errLogs.length > 0) {
          this.logs.set(errLogs);
        } else {
          this.logs.set([err?.error?.message || err?.message || 'Error applying configuration']);
        }
        this.dialogRef.disableClose = false;
      }
    });
  }

  copyLogs(): void {
    const text = this.logs().join('\n');
    if (!text) return;
    this.clipboard.copy(text);
    this.copiedLogs.set(true);
    setTimeout(() => this.copiedLogs.set(false), 2000);
  }

  getModuleIcon(name: string): string {
    switch ((name || '').toLowerCase()) {
      case 'peer':
        return 'devices';
      case 'rule':
        return 'security';
      case 'space':
        return 'domain';
      default:
        return 'settings';
    }
  }

  getModuleTitleKey(name: string): string {
    switch ((name || '').toLowerCase()) {
      case 'peer':
        return 'CONFIG.APPLY_DIALOG.MODULES.PEER';
      case 'rule':
        return 'CONFIG.APPLY_DIALOG.MODULES.RULE';
      case 'space':
        return 'CONFIG.APPLY_DIALOG.MODULES.SPACE';
      default:
        return 'CONFIG.APPLY_DIALOG.MODULES.CONFIG';
    }
  }

  close(): void {
    if (this.isApplying()) {
      return;
    }
    this.dialogRef.close(this.success());
  }
}

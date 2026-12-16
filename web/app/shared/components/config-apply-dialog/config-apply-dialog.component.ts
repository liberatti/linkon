import { Component, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective } from '@ngx-translate/core';
import { ConfigService } from 'app/services/config.service';

@Component({
  selector: 'app-config-apply-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatProgressSpinnerModule,
    TranslateDirective
  ],
  templateUrl: './config-apply-dialog.component.html',
  styleUrls: ['./config-apply-dialog.component.css']
})
export class ConfigApplyDialogComponent {
  private configService = inject(ConfigService);
  private dialogRef = inject(MatDialogRef<ConfigApplyDialogComponent>);

  readonly isApplying = signal<boolean>(false);
  readonly success = signal<boolean | null>(null);
  readonly logs = signal<string[]>([]);

  runApply(): void {
    if (this.isApplying()) {
      return;
    }
    this.isApplying.set(true);
    this.success.set(null);
    this.logs.set([]);

    this.configService.applyConfig().subscribe({
      next: (res) => {
        this.isApplying.set(false);
        this.success.set(Boolean(res?.success));
        this.logs.set(res?.logs || []);
      },
      error: (err) => {
        this.isApplying.set(false);
        this.success.set(false);
        const errLogs = err?.error?.logs;
        if (Array.isArray(errLogs) && errLogs.length > 0) {
          this.logs.set(errLogs);
        } else {
          this.logs.set([err?.error?.message || err?.message || 'Error applying configuration']);
        }
      }
    });
  }

  close(): void {
    this.dialogRef.close(this.success());
  }
}

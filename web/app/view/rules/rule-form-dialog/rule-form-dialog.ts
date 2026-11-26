import { Component, Inject, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective, TranslateService } from '@ngx-translate/core';
import { Peer } from '../../../models/peer';
import { RuleService } from '../../../services/rule.service';
import { NotificationService } from '../../../services/notification.service';

export interface RuleFormData {
  spaceId: number;
  peers: Peer[];
}

@Component({
  selector: 'app-rule-form-dialog',
  standalone: true,
  imports: [
    CommonModule,
    ReactiveFormsModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatProgressSpinnerModule,
    TranslateDirective
  ],
  templateUrl: './rule-form-dialog.html',
  styleUrls: ['./rule-form-dialog.css']
})
export class RuleFormDialogComponent {
  private fb = inject(FormBuilder);
  private ruleService = inject(RuleService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isSubmitting = signal(false);

  readonly form = this.fb.nonNullable.group({
    src_peer_id: ['', [Validators.required]],
    dst_peer_id: ['', [Validators.required]],
    proto: ['tcp' as 'tcp' | 'udp', [Validators.required]],
    port: [8080, [Validators.required, Validators.min(1), Validators.max(65535)]]
  });

  constructor(
    public dialogRef: MatDialogRef<RuleFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: RuleFormData
  ) {}

  onCancel(): void {
    this.dialogRef.close();
  }

  onSubmit(): void {
    if (this.form.invalid || this.isSubmitting()) {
      this.form.markAllAsTouched();
      return;
    }

    const raw = this.form.getRawValue();
    if (raw.src_peer_id === raw.dst_peer_id) {
      this.notificationService.error(
        this.translate.instant('RULES.MANAGEMENT.ERRORS.SAME_PEER')
      );
      return;
    }

    this.isSubmitting.set(true);
    this.ruleService
      .createRule(this.data.spaceId, {
        src_peer_id: raw.src_peer_id,
        dst_peer_id: raw.dst_peer_id,
        proto: raw.proto,
        port: Number(raw.port)
      })
      .subscribe({
        next: (created) => {
          this.isSubmitting.set(false);
          this.notificationService.success(
            this.translate.instant('RULES.MANAGEMENT.NOTIFICATIONS.CREATE_SUCCESS')
          );
          this.dialogRef.close(created);
        },
        error: () => {
          this.isSubmitting.set(false);
        }
      });
  }
}

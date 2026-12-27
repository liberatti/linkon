import { Component, Inject, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { Peer, PeerTransportMode } from 'app/models/peer';
import { PeerService } from 'app/services/peer.service';
import { NotificationService } from 'app/services/notification.service';

export interface PeerFormData {
  peer?: Peer;
  spaceId: number;
}

@Component({
  selector: 'app-peer-form-dialog',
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
    MatTooltipModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './peer-form-dialog.component.html',
  styleUrls: ['./peer-form-dialog.component.css']
})
export class PeerFormDialogComponent implements OnInit {
  private fb = inject(FormBuilder);
  private peerService = inject(PeerService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isSubmitting = signal(false);
  readonly isRegeneratingKeys = signal(false);
  readonly isRegeneratingPsk = signal(false);
  readonly isEditMode = signal(false);

  readonly form = this.fb.nonNullable.group({
    name: ['', [Validators.required, Validators.minLength(2)]],
    local_ip: [''],
    transport_mode: ['direct' as PeerTransportMode],
    public_key: [''],
    preshared_key: ['']
  });

  constructor(
    public dialogRef: MatDialogRef<PeerFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: PeerFormData
  ) {}

  ngOnInit(): void {
    this.form.controls.local_ip.disable();

    if (this.data?.peer) {
      this.isEditMode.set(true);
      this.form.patchValue({
        name: this.data.peer.name,
        local_ip: this.data.peer.local_ip,
        transport_mode: this.data.peer.transport_mode || 'direct',
        public_key: this.data.peer.public_key || '',
        preshared_key: this.data.peer.preshared_key || ''
      });
      this.form.controls.public_key.disable();
      this.form.controls.preshared_key.disable();
    } else if (this.data?.spaceId !== undefined) {
      this.peerService.getNextIp(this.data.spaceId).subscribe({
        next: (res) => {
          if (res?.local_ip) {
            this.form.controls.local_ip.setValue(res.local_ip);
          }
        },
        error: () => {}
      });
    }
  }

  onCancel(): void {
    this.dialogRef.close();
  }

  regenerateKeys(): void {
    const peer = this.data?.peer;
    if (!peer?.id || this.isRegeneratingKeys() || this.isRegeneratingPsk() || this.isSubmitting()) {
      return;
    }
    if (!window.confirm(this.translate.instant('PEERS.MANAGEMENT.FORM.REGENERATE_KEYS_CONFIRM'))) {
      return;
    }

    this.isRegeneratingKeys.set(true);
    this.peerService.regenerateKeys(peer.id).subscribe({
      next: (updated) => {
        this.isRegeneratingKeys.set(false);
        this.form.controls.public_key.setValue(updated.public_key || '');
        peer.public_key = updated.public_key;
        this.notificationService.success(
          this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.KEYS_REGENERATED')
        );
      },
      error: () => {
        this.isRegeneratingKeys.set(false);
        this.notificationService.error(
          this.translate.instant('NOTIFICATIONS.ERROR_GENERIC')
        );
      }
    });
  }

  regeneratePresharedKey(): void {
    const peer = this.data?.peer;
    if (!peer?.id || this.isRegeneratingPsk() || this.isRegeneratingKeys() || this.isSubmitting()) {
      return;
    }
    if (!window.confirm(this.translate.instant('PEERS.MANAGEMENT.FORM.REGENERATE_PSK_CONFIRM'))) {
      return;
    }

    this.isRegeneratingPsk.set(true);
    this.peerService.regeneratePresharedKey(peer.id).subscribe({
      next: (updated) => {
        this.isRegeneratingPsk.set(false);
        this.form.controls.preshared_key.setValue(updated.preshared_key || '');
        peer.preshared_key = updated.preshared_key;
        this.notificationService.success(
          this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.PSK_REGENERATED')
        );
      },
      error: () => {
        this.isRegeneratingPsk.set(false);
        this.notificationService.error(
          this.translate.instant('NOTIFICATIONS.ERROR_GENERIC')
        );
      }
    });
  }

  onSubmit(): void {
    if (this.form.invalid || this.isSubmitting()) {
      this.form.markAllAsTouched();
      return;
    }

    this.isSubmitting.set(true);
    const raw = this.form.getRawValue();

    if (this.isEditMode() && this.data.peer?.id) {
      this.peerService
        .update(this.data.peer.id, {
          name: raw.name.trim(),
          transport_mode: raw.transport_mode
        })
        .subscribe({
          next: (updated) => {
            this.isSubmitting.set(false);
            this.notificationService.success(
              this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.UPDATE_SUCCESS')
            );
            this.dialogRef.close(updated);
          },
          error: () => {
            this.isSubmitting.set(false);
          }
        });
    } else {
      const payload = {
        space_id: this.data.spaceId,
        name: raw.name.trim(),
        transport_mode: raw.transport_mode
      };

      this.peerService.save(payload).subscribe({
        next: (created) => {
          this.isSubmitting.set(false);
          this.notificationService.success(
            this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.CREATE_SUCCESS')
          );
          this.dialogRef.close(created);
        },
        error: () => {
          this.isSubmitting.set(false);
        }
      });
    }
  }
}

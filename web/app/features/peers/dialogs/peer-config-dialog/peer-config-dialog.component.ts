import { Component, Inject, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatSelectModule } from '@angular/material/select';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { Peer, PeerConfigBundle, PeerTransportMode } from 'app/models/peer';
import { PeerService } from 'app/services/peer.service';
import { NotificationService } from 'app/services/notification.service';

export interface PeerConfigDialogData {
  peer: Peer;
}

@Component({
  selector: 'app-peer-config-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatFormFieldModule,
    MatSelectModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './peer-config-dialog.component.html',
  styleUrls: ['./peer-config-dialog.component.css']
})
export class PeerConfigDialogComponent implements OnInit {
  private peerService = inject(PeerService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isLoading = signal<boolean>(true);
  readonly selectedMode = signal<PeerTransportMode>('direct');
  readonly bundle = signal<PeerConfigBundle | null>(null);

  constructor(
    public dialogRef: MatDialogRef<PeerConfigDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: PeerConfigDialogData
  ) {}

  ngOnInit(): void {
    const initialMode: PeerTransportMode = this.data.peer.transport_mode || 'direct';
    this.selectedMode.set(initialMode);
    this.loadBundle(initialMode);
  }

  onModeChange(mode: PeerTransportMode): void {
    this.selectedMode.set(mode);
    this.loadBundle(mode);
  }

  loadBundle(mode: PeerTransportMode): void {
    this.isLoading.set(true);
    this.peerService.getConfigBundle(this.data.peer.id, mode).subscribe({
      next: (res) => {
        this.bundle.set(res);
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
        this.notificationService.error(
          this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.DOWNLOAD_ERROR')
        );
      }
    });
  }

  copyText(text: string | null | undefined, successKey: string): void {
    if (!text) return;
    navigator.clipboard?.writeText(text).then(
      () => {
        this.notificationService.success(this.translate.instant(successKey));
      },
      () => {
        this.notificationService.error(this.translate.instant('NOTIFICATIONS.ERROR_GENERIC'));
      }
    );
  }

  downloadFile(): void {
    const current = this.bundle();
    if (!current) return;
    const blob = new Blob([current.config_content], { type: 'text/plain;charset=utf-8' });
    const url = window.URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = current.filename;
    anchor.click();
    window.URL.revokeObjectURL(url);
  }

  close(): void {
    this.dialogRef.close();
  }
}

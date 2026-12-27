import { Component, Inject, OnInit, computed, inject, signal } from '@angular/core';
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
import { ConfigService } from 'app/services/config.service';
import { PeerService } from 'app/services/peer.service';
import { NotificationService } from 'app/services/notification.service';

export interface PeerConfigDialogData {
  peer: Peer;
}

export type PeerClientOs = 'linux' | 'macos' | 'windows';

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
  private configService = inject(ConfigService);
  private peerService = inject(PeerService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isLoading = signal<boolean>(true);
  readonly wstunnelEnabled = signal<boolean>(false);
  readonly selectedMode = signal<PeerTransportMode>('direct');
  readonly selectedOs = signal<PeerClientOs>(this.detectClientOs());
  readonly bundle = signal<PeerConfigBundle | null>(null);
  readonly copiedTarget = signal<'cmd' | 'wg' | 'conf' | null>(null);

  readonly formattedWstunnelCommand = computed<string | null>(() => {
    const raw = this.bundle()?.wstunnel_command;
    if (!raw) return null;
    if (this.selectedOs() === 'windows') {
      return raw.replace(/^wstunnel\b/, 'wstunnel.exe');
    }
    return raw;
  });

  readonly linuxWgQuickCommand = computed<string | null>(() => {
    const filename = this.bundle()?.filename;
    if (!filename || this.selectedOs() !== 'linux') return null;
    return `sudo wg-quick up ./${filename}`;
  });

  readonly guideStepKeys = computed<string[]>(() => {
    const mode = this.selectedMode().toUpperCase();
    const os = this.selectedOs().toUpperCase();
    return [
      `PEERS.CONFIG_DIALOG.GUIDE.${mode}.${os}.STEP_1`,
      `PEERS.CONFIG_DIALOG.GUIDE.${mode}.${os}.STEP_2`
    ];
  });

  private copyResetTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(
    public dialogRef: MatDialogRef<PeerConfigDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: PeerConfigDialogData
  ) {}

  ngOnInit(): void {
    this.configService.getServicesStatus().subscribe({
      next: (status) => {
        const enabled = Boolean(status?.services?.wstunnel?.enabled);
        this.wstunnelEnabled.set(enabled);
        const initialMode: PeerTransportMode =
          enabled && this.data.peer.transport_mode === 'wstunnel' ? 'wstunnel' : 'direct';
        this.selectedMode.set(initialMode);
        this.loadBundle(initialMode);
      },
      error: () => {
        this.wstunnelEnabled.set(false);
        this.selectedMode.set('direct');
        this.loadBundle('direct');
      }
    });
  }

  onModeChange(mode: PeerTransportMode): void {
    this.selectedMode.set(mode);
    this.loadBundle(mode);
  }

  onOsChange(os: PeerClientOs): void {
    this.selectedOs.set(os);
  }

  private detectClientOs(): PeerClientOs {
    const ua = typeof navigator !== 'undefined' ? navigator.userAgent : '';
    if (/windows/i.test(ua)) return 'windows';
    if (/macintosh|mac os x/i.test(ua)) return 'macos';
    return 'linux';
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

  copyText(
    text: string | null | undefined,
    successKey: string,
    target: 'cmd' | 'wg' | 'conf'
  ): void {
    if (!text) return;
    navigator.clipboard?.writeText(text).then(
      () => {
        this.copiedTarget.set(target);
        if (this.copyResetTimer) {
          clearTimeout(this.copyResetTimer);
        }
        this.copyResetTimer = setTimeout(() => this.copiedTarget.set(null), 2000);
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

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
export type PeerClientType = 'wireguard' | 'linkon';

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
  readonly selectedClient = signal<PeerClientType>('linkon');
  readonly selectedOs = signal<PeerClientOs>(this.detectClientOs());
  readonly bundle = signal<PeerConfigBundle | null>(null);
  readonly copiedTarget = signal<'wg' | 'conf' | 'json' | null>(null);

  readonly linkonJsonFilename = computed<string>(() => {
    return `${this.data.peer.name}.json`;
  });

  readonly linkonJsonContent = computed<string>(() => {
    const current = this.bundle();
    if (!current) return '';
    const preferredMode: PeerTransportMode =
      current.wstunnel_enabled && (current.preferred_mode ?? current.mode) === 'wstunnel'
        ? 'wstunnel'
        : 'direct';
    return JSON.stringify(
      {
        mode: current.mode,
        preferred_mode: preferredMode,
        filename: current.filename,
        config_content: current.config_content,
        direct_endpoint: current.direct_endpoint ?? null,
        wstunnel_enabled: current.wstunnel_enabled,
        wstunnel_url: current.wstunnel_enabled ? (current.wstunnel_url ?? null) : null,
        wstunnel_port: current.wstunnel_enabled ? (current.wstunnel_port ?? null) : null,
        wstunnel_path_prefix: current.wstunnel_enabled ? (current.wstunnel_path_prefix ?? null) : null,
        wstunnel_command: current.wstunnel_enabled ? (current.wstunnel_command ?? null) : null
      },
      null,
      2
    );
  });

  readonly linuxWgQuickCommand = computed<string | null>(() => {
    const filename = this.bundle()?.filename;
    if (!filename || this.selectedOs() !== 'linux') return null;
    return `sudo wg-quick up ./${filename}`;
  });

  readonly guideStepKeys = computed<string[]>(() => {
    if (this.selectedClient() === 'linkon') {
      return [
        'PEERS.CONFIG_DIALOG.GUIDE.LINKON.STEP_1',
        'PEERS.CONFIG_DIALOG.GUIDE.LINKON.STEP_2'
      ];
    }
    const os = this.selectedOs().toUpperCase();
    return [
      `PEERS.CONFIG_DIALOG.GUIDE.DIRECT.${os}.STEP_1`,
      `PEERS.CONFIG_DIALOG.GUIDE.DIRECT.${os}.STEP_2`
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
        this.loadBundle(this.resolveModeForClient(this.selectedClient()));
      },
      error: () => {
        this.wstunnelEnabled.set(false);
        this.loadBundle('direct');
      }
    });
  }

  private resolveModeForClient(client: PeerClientType): PeerTransportMode {
    if (client === 'wireguard') {
      return 'direct';
    }
    return this.wstunnelEnabled() && this.data.peer.transport_mode === 'wstunnel'
      ? 'wstunnel'
      : 'direct';
  }

  onClientChange(client: PeerClientType): void {
    this.selectedClient.set(client);
    const neededMode = this.resolveModeForClient(client);
    if (this.bundle()?.mode !== neededMode) {
      this.loadBundle(neededMode);
    }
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
    target: 'wg' | 'conf' | 'json'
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
    const isLinkon = this.selectedClient() === 'linkon';
    const content = isLinkon ? this.linkonJsonContent() : current.config_content;
    const mime = isLinkon ? 'application/json;charset=utf-8' : 'text/plain;charset=utf-8';
    const filename = isLinkon ? this.linkonJsonFilename() : current.filename;

    const blob = new Blob([content], { type: mime });
    const url = window.URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = filename;
    anchor.click();
    window.URL.revokeObjectURL(url);
  }

  close(): void {
    this.dialogRef.close();
  }
}

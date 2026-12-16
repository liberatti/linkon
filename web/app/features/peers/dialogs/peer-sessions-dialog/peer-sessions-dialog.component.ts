import { Component, Inject, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import moment from 'moment';
import { Peer, PeerActiveSession, PeerSession } from 'app/models/peer';
import { PeerService } from 'app/services/peer.service';

export interface PeerSessionsDialogData {
  peer: Peer;
}

@Component({
  selector: 'app-peer-sessions-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatTableModule,
    MatProgressSpinnerModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './peer-sessions-dialog.component.html',
  styleUrls: ['./peer-sessions-dialog.component.css']
})
export class PeerSessionsDialogComponent implements OnInit {
  private peerService = inject(PeerService);
  private translate = inject(TranslateService);
  private dialogRef = inject(MatDialogRef<PeerSessionsDialogComponent>);

  readonly isLoading = signal<boolean>(true);
  readonly activeSession = signal<PeerActiveSession | null>(null);
  readonly history = signal<PeerSession[]>([]);

  readonly displayedColumns: string[] = [
    'created_at',
    'remote_ip',
    'duration',
    'bytes_sent',
    'bytes_received',
    'state'
  ];

  constructor(@Inject(MAT_DIALOG_DATA) public data: PeerSessionsDialogData) {}

  ngOnInit(): void {
    this.loadSessions();
  }

  loadSessions(): void {
    this.isLoading.set(true);
    this.peerService.getSessions(this.data.peer.id).subscribe({
      next: (res) => {
        this.activeSession.set(res?.active || null);
        this.history.set(res?.history || []);
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
      }
    });
  }

  formatEndpoint(ip?: string | null, port?: number | null): string {
    if (!ip) return '-';
    return port ? `${ip}:${port}` : ip;
  }

  formatDate(value?: string | null): string {
    if (!value) return '-';
    const fmt = this.translate.instant('FORMAT.DISPLAY.DATETIME') || 'DD/MM/YYYY HH:mm:ss';
    return moment(value).isValid() ? moment(value).format(fmt) : value;
  }

  formatDuration(startStr?: string | null, state?: string): string {
    if (!startStr || (state && state !== 'activated')) return '-';
    const start = moment(startStr);
    if (!start.isValid()) return '-';
    const diffSec = Math.max(0, moment().diff(start, 'seconds'));
    const h = Math.floor(diffSec / 3600);
    const m = Math.floor((diffSec % 3600) / 60);
    const s = diffSec % 60;
    if (h > 0) return `${h}h ${m}m ${s}s`;
    if (m > 0) return `${m}m ${s}s`;
    return `${s}s`;
  }

  formatBytes(bytes?: number): string {
    const val = Number(bytes || 0);
    if (val < 1024) return `${val} B`;
    if (val < 1024 * 1024) return `${(val / 1024).toFixed(1)} KB`;
    if (val < 1024 * 1024 * 1024) return `${(val / (1024 * 1024)).toFixed(2)} MB`;
    return `${(val / (1024 * 1024 * 1024)).toFixed(2)} GB`;
  }

  close(): void {
    this.dialogRef.close();
  }
}

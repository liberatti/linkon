import { Component, OnDestroy, OnInit, computed, effect, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import moment from 'moment';
import { Peer } from 'app/models/peer';
import { PeerService } from 'app/services/peer.service';
import { SpaceService } from 'app/services/space.service';
import { NotificationService } from 'app/services/notification.service';
import { ConfirmDialogComponent } from 'app/shared/components/confirm-dialog/confirm-dialog.component';
import { PeerFormDialogComponent } from 'app/features/peers/dialogs/peer-form-dialog/peer-form-dialog.component';
import { PeerSessionsDialogComponent } from 'app/features/peers/dialogs/peer-sessions-dialog/peer-sessions-dialog.component';

@Component({
  selector: 'app-peers',
  standalone: true,
  imports: [
    CommonModule,
    FormsModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatTooltipModule,
    MatTableModule,
    MatProgressSpinnerModule,
    MatDialogModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './peers.component.html',
  styleUrls: ['./peers.component.css']
})
export class PeersComponent implements OnInit, OnDestroy {
  private peerService = inject(PeerService);
  private spaceService = inject(SpaceService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);
  private dialog = inject(MatDialog);
  private pollInterval?: ReturnType<typeof setInterval>;

  readonly peers = signal<Peer[]>([]);
  readonly isLoading = signal<boolean>(true);
  readonly searchQuery = signal<string>('');
  readonly selectedSpace = this.spaceService.selectedSpace;

  readonly displayedColumns: string[] = [
    'name',
    'local_ip',
    'last_connected_at',
    'status',
    'actions'
  ];

  readonly filteredPeers = computed(() => {
    const query = this.searchQuery().toLowerCase().trim();
    const list = this.peers();
    if (!query) return list;
    return list.filter((p) =>
      p.name?.toLowerCase().includes(query) ||
      p.local_ip?.toLowerCase().includes(query) ||
      p.public_key?.toLowerCase().includes(query)
    );
  });

  constructor() {
    effect(() => {
      const space = this.selectedSpace();
      if (space?.id !== undefined) {
        this.loadPeers();
      }
    });
  }

  ngOnInit(): void {
    this.loadPeers();
    this.pollInterval = setInterval(() => {
      this.loadPeers(false);
    }, 15000);
  }

  ngOnDestroy(): void {
    if (this.pollInterval) {
      clearInterval(this.pollInterval);
    }
  }

  loadPeers(showSpinner: boolean = true): void {
    const spaceId = this.selectedSpace()?.id;
    if (showSpinner) {
      this.isLoading.set(true);
    }
    const req$ = spaceId !== undefined
      ? this.peerService.getBySpace(spaceId)
      : this.peerService.get();

    req$.subscribe({
      next: (res) => {
        this.peers.set(res?.data || []);
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
        this.notificationService.error(
          this.translate.instant('NOTIFICATIONS.ERROR_GENERIC')
        );
      }
    });
  }

  formatDate(value?: string | null): string {
    if (!value) return '-';
    const fmt = this.translate.instant('FORMAT.DISPLAY.DATETIME') || 'DD/MM/YYYY HH:mm:ss';
    return moment(value).isValid() ? moment(value).format(fmt) : value;
  }

  openCreateDialog(): void {
    const spaceId = this.selectedSpace()?.id;
    if (spaceId === undefined) return;

    const dialogRef = this.dialog.open(PeerFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: { spaceId }
    });

    dialogRef.afterClosed().subscribe((created: Peer | undefined) => {
      if (created) this.loadPeers();
    });
  }

  openEditDialog(peer: Peer): void {
    const spaceId = peer.space_id ?? this.selectedSpace()?.id ?? 1;
    const dialogRef = this.dialog.open(PeerFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: { peer, spaceId }
    });

    dialogRef.afterClosed().subscribe((updated: Peer | undefined) => {
      if (updated) this.loadPeers();
    });
  }

  openSessionsDialog(peer: Peer): void {
    this.dialog.open(PeerSessionsDialogComponent, {
      width: '760px',
      maxWidth: '95vw',
      data: { peer }
    });
  }

  deletePeer(peer: Peer): void {
    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      width: '400px',
      data: {
        title: this.translate.instant('PEERS.MANAGEMENT.DELETE.CONFIRM_TITLE'),
        message: this.translate.instant('PEERS.MANAGEMENT.DELETE.CONFIRM_MESSAGE', {
          name: peer.name
        })
      }
    });

    dialogRef.afterClosed().subscribe((confirmed: boolean) => {
      if (!confirmed) return;
      this.peerService.removeById(peer.id).subscribe({
        next: () => {
          this.notificationService.success(
            this.translate.instant('PEERS.MANAGEMENT.DELETE.SUCCESS')
          );
          this.loadPeers();
        },
        error: () => {
          this.notificationService.error(
            this.translate.instant('PEERS.MANAGEMENT.DELETE.ERROR')
          );
        }
      });
    });
  }

  downloadConfig(peer: Peer): void {
    this.peerService.downloadConfig(peer.id).subscribe({
      next: (blob) => {
        if (blob.type && blob.type.includes('text/html')) {
          this.notificationService.error(
            this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.DOWNLOAD_ERROR')
          );
          return;
        }
        const url = window.URL.createObjectURL(blob);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = `${peer.name}.conf`;
        anchor.click();
        window.URL.revokeObjectURL(url);
      },
      error: () => {
        this.notificationService.error(
          this.translate.instant('PEERS.MANAGEMENT.NOTIFICATIONS.DOWNLOAD_ERROR')
        );
      }
    });
  }
}

import { Component, OnInit, inject, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatChipsModule } from '@angular/material/chips';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslatePipe, TranslateDirective, TranslateService } from '@ngx-translate/core';
import moment from 'moment';
import { Space } from '../../models/space';
import { AuthService } from '../../services/auth.service';
import { SpaceService } from '../../services/space.service';
import { NotificationService } from '../../services/notification.service';
import { ConfirmDialogComponent } from '../../components/confirm-dialog/confirm-dialog.component';
import { SpaceFormDialogComponent } from './space-form-dialog/space-form-dialog';

@Component({
  selector: 'app-spaces',
  standalone: true,
  imports: [
    CommonModule,
    RouterModule,
    FormsModule,
    MatCardModule,
    MatButtonModule,
    MatIconModule,
    MatTooltipModule,
    MatTableModule,
    MatProgressSpinnerModule,
    MatChipsModule,
    MatDialogModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './spaces.html',
  styleUrls: ['./spaces.css']
})
export class SpacesComponent implements OnInit {
  private authService = inject(AuthService);
  private spaceService = inject(SpaceService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);
  private dialog = inject(MatDialog);

  readonly spaces = signal<Space[]>([]);
  readonly isLoading = signal<boolean>(true);
  readonly searchQuery = signal<string>('');
  readonly selectedSpace = this.spaceService.selectedSpace;
  readonly canCreateSpace = computed(() =>
    this.authService.hasAnyAuthority(['superuser'])
  );

  readonly displayedColumns: string[] = [
    'name',
    'description',
    'created_at',
    'updated_at',
    'actions'
  ];

  readonly filteredSpaces = computed(() => {
    const query = this.searchQuery().toLowerCase().trim();
    const list = this.spaces();
    if (!query) {
      return list;
    }
    return list.filter(s =>
      s.name?.toLowerCase().includes(query) ||
      (s.description && s.description.toLowerCase().includes(query))
    );
  });

  ngOnInit(): void {
    this.loadSpaces();
  }

  loadSpaces(): void {
    this.isLoading.set(true);
    this.spaceService.get().subscribe({
      next: (res) => {
        const list = res?.data || [];
        this.spaces.set(list);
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

  openCreateDialog(): void {
    const dialogRef = this.dialog.open(SpaceFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: {}
    });

    dialogRef.afterClosed().subscribe((created: Space | undefined) => {
      if (created) {
        this.loadSpaces();
        if (!this.selectedSpace()) {
          this.spaceService.setSelectedSpace(created);
        }
      }
    });
  }

  openEditDialog(space: Space): void {
    const dialogRef = this.dialog.open(SpaceFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: { space }
    });

    dialogRef.afterClosed().subscribe((updated: Space | undefined) => {
      if (updated) {
        this.loadSpaces();
        if (this.selectedSpace()?.id === space.id) {
          this.spaceService.setSelectedSpace(updated);
        }
      }
    });
  }

  deleteSpace(space: Space): void {
    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      width: '420px',
      maxWidth: '92vw',
      data: {
        titleKey: 'SPACES.MANAGEMENT.DELETE.CONFIRM_TITLE',
        messageKey: 'SPACES.MANAGEMENT.DELETE.CONFIRM_MESSAGE',
        messageParams: { name: space.name },
        confirmColor: 'warn',
        confirmTextKey: 'ACTIONS.DELETE',
        cancelTextKey: 'ACTIONS.CANCEL',
        icon: 'delete_outline'
      }
    });

    dialogRef.afterClosed().subscribe((confirmed: boolean) => {
      if (!confirmed || space.id === undefined) {
        return;
      }

      this.isLoading.set(true);
      this.spaceService.removeById(space.id).subscribe({
        next: () => {
          this.notificationService.success(
            this.translate.instant('SPACES.MANAGEMENT.DELETE.SUCCESS')
          );
          if (this.selectedSpace()?.id === space.id) {
            const remaining = this.spaces().filter(s => s.id !== space.id);
            if (remaining.length > 0) {
              this.spaceService.setSelectedSpace(remaining[0]);
            } else {
              this.spaceService.selectedSpace.set(null);
            }
          }
          this.loadSpaces();
        },
        error: (err) => {
          this.isLoading.set(false);
          const msg = err?.error?.message || err?.message || this.translate.instant('SPACES.MANAGEMENT.DELETE.ERROR');
          this.notificationService.error(msg);
        }
      });
    });
  }

  setActiveSpace(space: Space): void {
    this.spaceService.setSelectedSpace(space);
    this.notificationService.success(
      this.translate.instant('SPACES.MANAGEMENT.NOTIFICATIONS.ACTIVATED_SUCCESS', {
        name: space.name
      })
    );
  }

  getSpaceInitial(space: Space): string {
    return (space?.name || 'S').trim().charAt(0).toUpperCase();
  }

  formatDate(dateStr?: string): string {
    if (!dateStr) {
      return '-';
    }
    const m = moment(dateStr);
    return m.isValid() ? m.format('DD/MM/YYYY HH:mm') : '-';
  }
}

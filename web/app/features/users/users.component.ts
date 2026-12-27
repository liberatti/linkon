import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MatCardModule } from '@angular/material/card';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatTooltipModule } from '@angular/material/tooltip';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatChipsModule } from '@angular/material/chips';
import { MatDialog, MatDialogModule } from '@angular/material/dialog';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import moment from 'moment';
import { User } from 'app/models/auth';
import { UserService } from 'app/services/user.service';
import { AuthService } from 'app/services/auth.service';
import { NotificationService } from 'app/services/notification.service';
import { ConfirmDialogComponent } from 'app/shared/components/confirm-dialog/confirm-dialog.component';
import { UserFormDialogComponent } from 'app/features/users/dialogs/user-form-dialog/user-form-dialog.component';

@Component({
  selector: 'app-users',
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
    MatChipsModule,
    MatDialogModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './users.component.html',
  styleUrls: ['./users.component.css']
})
export class UsersComponent implements OnInit {
  private userService = inject(UserService);
  private authService = inject(AuthService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);
  private dialog = inject(MatDialog);

  readonly users = signal<User[]>([]);
  readonly isLoading = signal<boolean>(true);
  readonly searchQuery = signal<string>('');

  readonly displayedColumns: string[] = [
    'username',
    'email',
    'name',
    'role',
    'status',
    'created_at',
    'actions'
  ];

  readonly filteredUsers = computed(() => {
    const query = this.searchQuery().toLowerCase().trim();
    const list = this.users();
    if (!query) return list;
    return list.filter((u) =>
      u.username?.toLowerCase().includes(query) ||
      u.email?.toLowerCase().includes(query) ||
      (u.first_name && u.first_name.toLowerCase().includes(query)) ||
      (u.last_name && u.last_name.toLowerCase().includes(query))
    );
  });

  readonly activeCount = computed(() =>
    this.users().filter((u) => u.is_active !== false).length
  );

  ngOnInit(): void {
    this.loadUsers();
  }

  loadUsers(): void {
    this.isLoading.set(true);
    this.userService.get().subscribe({
      next: (res) => {
        this.users.set(res?.data || []);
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

  isSelf(user: User): boolean {
    return String(user.id) === String(this.authService.currentUser?.id || '');
  }

  getFullName(user: User): string {
    return [user.first_name, user.last_name].filter(Boolean).join(' ').trim() || '-';
  }

  formatDate(value?: string): string {
    if (!value) return '-';
    const fmt = this.translate.instant('FORMAT.DISPLAY.DATETIME') || 'DD/MM/YYYY HH:mm:ss';
    return moment(value).isValid() ? moment(value).format(fmt) : value;
  }

  openCreateDialog(): void {
    const dialogRef = this.dialog.open(UserFormDialogComponent, {
      width: '500px',
      maxWidth: '92vw',
      data: {}
    });

    dialogRef.afterClosed().subscribe((created: User | undefined) => {
      if (created) {
        this.loadUsers();
      }
    });
  }

  openEditDialog(user: User): void {
    const dialogRef = this.dialog.open(UserFormDialogComponent, {
      width: '500px',
      maxWidth: '92vw',
      data: { user }
    });

    dialogRef.afterClosed().subscribe((updated: User | undefined) => {
      if (updated) {
        this.loadUsers();
      }
    });
  }

  deleteUser(user: User): void {
    if (this.isSelf(user)) return;

    const dialogRef = this.dialog.open(ConfirmDialogComponent, {
      width: '400px',
      data: {
        title: this.translate.instant('USERS.MANAGEMENT.DELETE.CONFIRM_TITLE'),
        message: this.translate.instant('USERS.MANAGEMENT.DELETE.CONFIRM_MESSAGE', {
          username: user.username
        })
      }
    });

    dialogRef.afterClosed().subscribe((confirmed: boolean) => {
      if (!confirmed) return;
      this.userService.removeById(user.id).subscribe({
        next: () => {
          this.notificationService.success(
            this.translate.instant('USERS.MANAGEMENT.DELETE.SUCCESS')
          );
          this.loadUsers();
        },
        error: () => {
          this.notificationService.error(
            this.translate.instant('USERS.MANAGEMENT.DELETE.ERROR')
          );
        }
      });
    });
  }
}

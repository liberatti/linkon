import { Component, Inject, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MAT_DIALOG_DATA, MatDialogModule, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import { MatSlideToggleModule } from '@angular/material/slide-toggle';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { TranslateDirective, TranslatePipe, TranslateService } from '@ngx-translate/core';
import { User } from 'app/models/auth';
import { UserService } from 'app/services/user.service';
import { NotificationService } from 'app/services/notification.service';

export interface UserFormData {
  user?: User;
}

@Component({
  selector: 'app-user-form-dialog',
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
    MatSlideToggleModule,
    MatProgressSpinnerModule,
    TranslateDirective,
    TranslatePipe
  ],
  templateUrl: './user-form-dialog.component.html',
  styleUrls: ['./user-form-dialog.component.css']
})
export class UserFormDialogComponent implements OnInit {
  private fb = inject(FormBuilder);
  private userService = inject(UserService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly isSubmitting = signal(false);
  readonly isEditMode = signal(false);
  readonly hidePassword = signal(true);

  readonly roles = ['superuser', 'admin', 'viewer'];

  readonly form = this.fb.nonNullable.group({
    username: ['', [Validators.required, Validators.minLength(3)]],
    email: ['', [Validators.required, Validators.email]],
    first_name: [''],
    last_name: [''],
    role: ['admin', [Validators.required]],
    is_active: [true],
    password: ['']
  });

  constructor(
    public dialogRef: MatDialogRef<UserFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: UserFormData = {}
  ) {}

  ngOnInit(): void {
    if (this.data?.user) {
      this.isEditMode.set(true);
      this.form.patchValue({
        username: this.data.user.username || '',
        email: this.data.user.email || '',
        first_name: this.data.user.first_name || '',
        last_name: this.data.user.last_name || '',
        role: this.data.user.role || 'admin',
        is_active: this.data.user.is_active !== false
      });
      this.form.controls.username.disable();
      this.form.controls.password.setValidators([Validators.minLength(6)]);
    } else {
      this.form.controls.password.setValidators([Validators.required, Validators.minLength(6)]);
    }
    this.form.controls.password.updateValueAndValidity();
  }

  togglePasswordVisibility(): void {
    this.hidePassword.update((v) => !v);
  }

  onCancel(): void {
    this.dialogRef.close();
  }

  onSubmit(): void {
    if (this.form.invalid || this.isSubmitting()) {
      this.form.markAllAsTouched();
      return;
    }

    this.isSubmitting.set(true);
    const raw = this.form.getRawValue();

    if (this.isEditMode() && this.data.user?.id) {
      const payload: any = {
        email: raw.email.trim().toLowerCase(),
        first_name: raw.first_name.trim() || null,
        last_name: raw.last_name.trim() || null,
        role: raw.role,
        is_active: raw.is_active
      };
      if (raw.password.trim()) {
        payload.password = raw.password;
      }

      this.userService.update(this.data.user.id, payload).subscribe({
        next: (updated) => {
          this.isSubmitting.set(false);
          this.notificationService.success(
            this.translate.instant('USERS.MANAGEMENT.NOTIFICATIONS.UPDATE_SUCCESS')
          );
          this.dialogRef.close(updated);
        },
        error: () => {
          this.isSubmitting.set(false);
        }
      });
    } else {
      const payload: any = {
        username: raw.username.trim(),
        email: raw.email.trim().toLowerCase(),
        password: raw.password,
        first_name: raw.first_name.trim() || null,
        last_name: raw.last_name.trim() || null,
        role: raw.role,
        is_active: raw.is_active
      };

      this.userService.save(payload).subscribe({
        next: (created) => {
          this.isSubmitting.set(false);
          this.notificationService.success(
            this.translate.instant('USERS.MANAGEMENT.NOTIFICATIONS.CREATE_SUCCESS')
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

import { Component, Inject, OnInit, signal, inject } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { FormsModule } from '@angular/forms';
import { TranslatePipe, TranslateDirective, TranslateService } from '@ngx-translate/core';
import { Space } from 'app/models/space';
import { SpaceService } from 'app/services/space.service';
import { NotificationService } from 'app/services/notification.service';

export interface SpaceFormData {
  space?: Space;
}

@Component({
  selector: 'app-space-form-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatFormFieldModule,
    MatInputModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    FormsModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './space-form-dialog.component.html',
  styleUrls: ['./space-form-dialog.component.css']
})
export class SpaceFormDialogComponent implements OnInit {
  private spaceService = inject(SpaceService);
  private notificationService = inject(NotificationService);
  private translate = inject(TranslateService);

  readonly name = signal<string>('');
  readonly description = signal<string>('');
  readonly isSubmitting = signal<boolean>(false);
  readonly isEditMode = signal<boolean>(false);

  constructor(
    public dialogRef: MatDialogRef<SpaceFormDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: SpaceFormData = {}
  ) {}

  ngOnInit(): void {
    if (this.data?.space) {
      this.isEditMode.set(true);
      this.name.set(this.data.space.name || '');
      this.description.set(this.data.space.description || '');
    }
  }

  isValid(): boolean {
    return this.name().trim().length >= 3;
  }

  onSubmit(): void {
    if (!this.isValid() || this.isSubmitting()) {
      return;
    }

    this.isSubmitting.set(true);
    const trimmedName = this.name().trim();
    const trimmedDesc = this.description().trim();

    if (this.isEditMode() && this.data.space?.id !== undefined) {
      const payload: Partial<Space> = {
        name: trimmedName,
        description: trimmedDesc
      };
      this.spaceService.update(this.data.space.id, payload).subscribe({
        next: (updated) => {
          this.isSubmitting.set(false);
          this.notificationService.success(
            this.translate.instant('SPACES.MANAGEMENT.NOTIFICATIONS.UPDATE_SUCCESS')
          );
          this.dialogRef.close(updated);
        },
        error: (err) => {
          this.isSubmitting.set(false);
          const msg = err?.error?.message || err?.message || this.translate.instant('NOTIFICATIONS.ERROR_GENERIC');
          this.notificationService.error(msg);
        }
      });
    } else {
      const payload: Partial<Space> = {
        name: trimmedName,
        description: trimmedDesc
      };
      this.spaceService.save(payload).subscribe({
        next: (created) => {
          this.isSubmitting.set(false);
          this.notificationService.success(
            this.translate.instant('SPACES.MANAGEMENT.NOTIFICATIONS.CREATE_SUCCESS')
          );
          this.dialogRef.close(created);
        },
        error: (err) => {
          this.isSubmitting.set(false);
          const msg = err?.error?.message || err?.message || this.translate.instant('NOTIFICATIONS.ERROR_GENERIC');
          this.notificationService.error(msg);
        }
      });
    }
  }

  onCancel(): void {
    this.dialogRef.close();
  }
}

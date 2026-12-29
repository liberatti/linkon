import { CommonModule } from '@angular/common';
import { Component, Inject } from '@angular/core';
import { MAT_SNACK_BAR_DATA, MatSnackBarRef } from '@angular/material/snack-bar';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatDialog } from '@angular/material/dialog';
import { TranslatePipe } from '@ngx-translate/core';
import { APIErrorResponse } from 'app/models/shared';
import { ErrorDetailsDialogComponent } from 'app/shared/components/error-details-dialog/error-details-dialog.component';

export interface SnackbarData {
  message?: string;
  messages?: string[];
  errorData?: APIErrorResponse;
}

@Component({
  selector: 'app-multi-snackbar',
  standalone: true,
  imports: [CommonModule, MatButtonModule, MatIconModule, TranslatePipe],
  templateUrl: './multi-snackbar.component.html',
  styleUrls: ['./multi-snackbar.component.css']
})
export class MultiSnackbarComponent {
  constructor(
    public snackBarRef: MatSnackBarRef<MultiSnackbarComponent>,
    @Inject(MAT_SNACK_BAR_DATA) public data: SnackbarData,
    private dialog: MatDialog
  ) {}

  openDetails(): void {
    if (this.data.errorData) {
      this.dialog.open(ErrorDetailsDialogComponent, {
        data: this.data.errorData,
        width: '860px',
        maxWidth: '94vw'
      });
      this.snackBarRef.dismiss();
    }
  }
}
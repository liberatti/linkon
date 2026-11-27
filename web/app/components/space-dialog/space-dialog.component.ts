import { Component, Inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialog, MatDialogModule, MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { FormsModule } from '@angular/forms';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { Space } from 'app/models/space';
import { SpaceService } from 'app/services/space.service';
import { SpaceFormDialogComponent } from '../space-form-dialog/space-form-dialog';

export interface SpaceDialogData {
  selectedSpace?: Space | null;
}

@Component({
  selector: 'app-space-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatListModule,
    MatTableModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    FormsModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './space-dialog.component.html',
  styleUrls: ['./space-dialog.component.css']
})
export class SpaceDialogComponent implements OnInit {
  readonly spaces = signal<Space[]>([]);
  readonly isLoading = signal<boolean>(true);
  readonly searchTerm = signal<string>('');
  readonly selectedSpace = signal<Space | null>(null);
  readonly displayedColumns: string[] = ['selected', 'name', 'subnet', 'id'];

  readonly filteredSpaces = computed(() => {
    const term = this.searchTerm().toLowerCase().trim();
    const list = this.spaces();
    if (!term) {
      return list;
    }
    return list.filter(s =>
      s.name?.toLowerCase().includes(term) ||
      (s.description && s.description.toLowerCase().includes(term)) ||
      (s.subnet && s.subnet.toLowerCase().includes(term)) ||
      String(s.id).includes(term)
    );
  });

  constructor(
    public dialogRef: MatDialogRef<SpaceDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: SpaceDialogData,
    private spaceService: SpaceService,
    private dialog: MatDialog
  ) {
    if (data?.selectedSpace) {
      this.selectedSpace.set(data.selectedSpace);
    }
  }

  ngOnInit(): void {
    this.loadSpaces();
  }

  loadSpaces(): void {
    this.isLoading.set(true);
    this.spaceService.get().subscribe({
      next: (res: any) => {
        const list: Space[] = Array.isArray(res) ? res : (res?.data || []);
        this.spaces.set(list);
        if (!this.selectedSpace() && list.length > 0) {
          this.selectedSpace.set(list[0]);
        }
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
      }
    });
  }

  openCreateDialog(): void {
    const createRef = this.dialog.open(SpaceFormDialogComponent, {
      width: '480px',
      maxWidth: '92vw',
      data: {}
    });

    createRef.afterClosed().subscribe((created: Space | undefined) => {
      if (created) {
        this.selectedSpace.set(created);
        this.spaceService.setSelectedSpace(created);
        this.loadSpaces();
      }
    });
  }

  select(space: Space): void {
    this.selectedSpace.set(space);
    this.dialogRef.close(space);
  }

  onCancel(): void {
    this.dialogRef.close();
  }

  getSpaceInitial(space: Space): string {
    return (space?.name || 'S').trim().charAt(0).toUpperCase();
  }
}

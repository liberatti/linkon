import { Component, Inject, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { MatListModule } from '@angular/material/list';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { FormsModule } from '@angular/forms';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { Project } from 'app/models/project';
import { ProjectService } from 'app/services/project.service';

export interface ProjectDialogData {
  selectedProject?: Project | null;
}

@Component({
  selector: 'app-project-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatListModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    FormsModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './project-dialog.component.html',
  styleUrls: ['./project-dialog.component.css']
})
export class ProjectDialogComponent implements OnInit {
  readonly projects = signal<Project[]>([]);
  readonly isLoading = signal<boolean>(true);
  readonly searchTerm = signal<string>('');
  readonly selectedProject = signal<Project | null>(null);

  readonly filteredProjects = computed(() => {
    const term = this.searchTerm().toLowerCase().trim();
    const list = this.projects();
    if (!term) {
      return list;
    }
    return list.filter(p =>
      p.name?.toLowerCase().includes(term) ||
      (p.description && p.description.toLowerCase().includes(term))
    );
  });

  constructor(
    public dialogRef: MatDialogRef<ProjectDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: ProjectDialogData,
    private projectService: ProjectService
  ) {
    if (data?.selectedProject) {
      this.selectedProject.set(data.selectedProject);
    }
  }

  ngOnInit(): void {
    this.isLoading.set(true);
    this.projectService.get().subscribe({
      next: (res) => {
        const list = res.data || [];
        this.projects.set(list);
        if (!this.selectedProject() && list.length > 0) {
          this.selectedProject.set(list[0]);
        }
        this.isLoading.set(false);
      },
      error: () => {
        this.isLoading.set(false);
      }
    });
  }

  select(project: Project): void {
    this.selectedProject.set(project);
    this.dialogRef.close(project);
  }

  onCancel(): void {
    this.dialogRef.close();
  }

  getProjectInitial(project: Project): string {
    return (project?.name || 'P').trim().charAt(0).toUpperCase();
  }
}

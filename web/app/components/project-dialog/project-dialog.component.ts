import { Component, Inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { MatDialogModule, MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import { ProjectItem } from 'app/models/resource';
import { ProjectService } from 'app/services/project.service';

@Component({
  selector: 'app-project-dialog',
  standalone: true,
  imports: [
    CommonModule,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './project-dialog.component.html',
  styleUrls: ['./project-dialog.component.css']
})
export class ProjectDialogComponent implements OnInit {
  projects: ProjectItem[] = [];
  constructor(
    public dialogRef: MatDialogRef<ProjectDialogComponent>,
    @Inject(MAT_DIALOG_DATA) public data: ProjectItem,
    private projectService: ProjectService
  ) { }

  ngOnInit(): void {
    this.projectService.get().subscribe((res) => {
      this.projects = res.data;
    });
  }

  onConfirm(): void {

  }

  onCancel(): void {
    this.dialogRef.close(false);
  }
}

import { Injectable, Injector, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { APIService } from './api.service';
import { Project } from 'app/models/project';
import { Page } from 'app/models/shared';
import { LocalStorageService } from './localstorage.service';

@Injectable({
  providedIn: 'root'
})
export class ProjectService extends APIService<Project, number | string> {
  readonly selectedProject = signal<Project | null>(null);

  constructor(
    protected override injector: Injector,
    private localStorageService: LocalStorageService
  ) {
    super(injector, 'project');
    const cached = this.localStorageService.get('selected_project');
    if (cached) {
      this.selectedProject.set(cached);
    }
  }

  loadSelectedProjectFromStorage(): Project | null {
    const cached = this.localStorageService.get('selected_project');
    if (cached) {
      this.selectedProject.set(cached);
    }
    return cached;
  }

  setSelectedProject(project: Project): void {
    this.selectedProject.set(project);
    this.localStorageService.set('selected_project', project);
  }

  loadProjects(): Observable<Page<Project>> {
    return this.get().pipe(
      tap((res) => {
        if (res?.data && res.data.length > 0) {
          const current = this.selectedProject();
          const match = current ? res.data.find(p => p.id === current.id) : null;
          if (match) {
            this.setSelectedProject(match);
          } else if (!current) {
            this.setSelectedProject(res.data[0]);
          }
        }
      })
    );
  }

  initialize(): Observable<Page<Project>> {
    return this.httpClient.get<Page<Project>>(`${this.END_POINT}/activate`).pipe(
      tap((res) => {
        if (res?.data && res.data.length > 0 && !this.selectedProject()) {
          this.setSelectedProject(res.data[0]);
        }
      })
    );
  }
}

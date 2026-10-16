import { Injectable, Injector } from '@angular/core';
import { Observable } from 'rxjs';
import { ProjectItem } from 'app/models/resource';
import { APIService } from './api.service';
import { Project } from 'app/models/project';
import { Page } from 'app/models/shared';

@Injectable({
  providedIn: 'root'
})
export class ProjectService extends APIService<ProjectItem, string> {
  constructor(protected override injector: Injector) {
    super(injector, 'project');
  }

  initialize(): Observable<Page<Project>> {
    return this.httpClient.get<Page<Project>>(`${this.END_POINT}/activate`);
  }
}

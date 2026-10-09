import { Injectable, Injector, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { REST_API_URL } from '../app.config';
import { ProjectItem } from 'app/models/resource';
import { APIService } from './api.service';
import { LocalStorageService } from './localstorage.service';

@Injectable({
  providedIn: 'root'
})
export class ProjectService extends APIService<ProjectItem, string> {
  constructor(protected override injector: Injector) {
    super(injector, 'project');
  }
}

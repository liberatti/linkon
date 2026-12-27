import { Injectable, Injector, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { REST_API_URL } from 'app/app.tokens';
import { AgentItem, DashboardMetrics, SystemHealth } from 'app/models/health';
import { APIService } from './api.service';

@Injectable({
  providedIn: 'root'
})
export class HealthService extends APIService<SystemHealth, string> {
  constructor(protected override injector: Injector) {
    super(injector, 'health');
  }

  getHealth(): Observable<SystemHealth> {
    return this.httpClient.get<SystemHealth>(`${this.END_POINT}`);
  }

  getDashboardMetrics(
    agentWindowSeconds: number = 300,
    configWindowMinutes: number = 5
  ): Observable<DashboardMetrics> {
    const params = new HttpParams()
      .set('agent_window', agentWindowSeconds.toString())
      .set('config_window', configWindowMinutes.toString());

    return this.httpClient
      .get<{ data: DashboardMetrics }>(`${this.END_POINT}/dashboard`, { params })
      .pipe(map(res => res.data));
  }

  getAgents(windowSeconds: number = 300): Observable<AgentItem[]> {
    const params = new HttpParams().set('window', windowSeconds.toString());
    return this.httpClient
      .get<{ data: AgentItem[] }>(`${this.END_POINT}/agents`, { params })
      .pipe(map(res => res.data));
  }
}

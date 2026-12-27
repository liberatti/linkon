import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { REST_API_URL } from 'app/app.tokens';
import {
  ConfigApplyResult,
  ServicesStatusResponse,
  WireGuardConfig
} from 'app/models/config';

@Injectable({
  providedIn: 'root'
})
export class ConfigService {
  private http = inject(HttpClient);
  private baseUrl = inject(REST_API_URL);

  getConfig(): Observable<WireGuardConfig> {
    return this.http.get<WireGuardConfig>(`${this.baseUrl}/api/config`);
  }

  getServicesStatus(): Observable<ServicesStatusResponse> {
    return this.http.get<ServicesStatusResponse>(`${this.baseUrl}/api/config/status`);
  }

  updateConfig(payload: Partial<WireGuardConfig>): Observable<WireGuardConfig> {
    return this.http.put<WireGuardConfig>(`${this.baseUrl}/api/config`, payload);
  }

  applyConfig(): Observable<ConfigApplyResult> {
    return this.http.post<ConfigApplyResult>(`${this.baseUrl}/api/config/apply`, {});
  }

  exportConfig(): Observable<Blob> {
    return this.http.get(`${this.baseUrl}/api/config/export`, {
      responseType: 'blob'
    });
  }

  importConfig(payload: unknown): Observable<{ success: boolean }> {
    return this.http.post<{ success: boolean }>(`${this.baseUrl}/api/config/import`, payload);
  }
}

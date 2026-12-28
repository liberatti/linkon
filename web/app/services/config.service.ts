import { HttpClient } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable } from 'rxjs';
import { REST_API_URL } from 'app/app.tokens';
import {
  ConfigApplyResult,
  ServicesStatusResponse,
  WireGuardConfig
} from 'app/models/config';

export type ConfigExportScope = 'basic' | 'full';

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

  exportConfig(scope: ConfigExportScope = 'full'): Observable<Blob> {
    return this.http.get(`${this.baseUrl}/api/config/export`, {
      params: { scope },
      responseType: 'blob'
    });
  }

  importConfig(payload: unknown): Observable<{ success: boolean; scope?: ConfigExportScope }> {
    return this.http.post<{ success: boolean; scope?: ConfigExportScope }>(
      `${this.baseUrl}/api/config/import`,
      payload
    );
  }
}

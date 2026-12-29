import { HttpClient } from '@angular/common/http';
import { computed, inject, Injectable, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { REST_API_URL } from 'app/app.tokens';
import {
  ConfigApplyResult,
  DashboardSummaryResponse,
  PendingChange,
  PendingChangesResponse,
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

  readonly pendingChanges = signal<PendingChange[]>([]);
  readonly pendingCount = computed<number>(() => this.pendingChanges().length);

  getConfig(): Observable<WireGuardConfig> {
    return this.http.get<WireGuardConfig>(`${this.baseUrl}/api/config`);
  }

  getServicesStatus(): Observable<ServicesStatusResponse> {
    return this.http.get<ServicesStatusResponse>(`${this.baseUrl}/api/config/status`);
  }

  getDashboardSummary(): Observable<DashboardSummaryResponse> {
    return this.http.get<DashboardSummaryResponse>(`${this.baseUrl}/api/config/dashboard`).pipe(
      tap((res) => {
        if (Array.isArray(res?.pending_changes?.items)) {
          this.pendingChanges.set(res.pending_changes.items);
        }
      })
    );
  }

  getChanges(): Observable<PendingChangesResponse> {
    return this.http.get<PendingChangesResponse>(`${this.baseUrl}/api/config/changes`).pipe(
      tap((res) => {
        this.pendingChanges.set(Array.isArray(res?.data) ? res.data : []);
      })
    );
  }

  refreshPendingChanges(): void {
    this.getChanges().subscribe({
      error: () => {}
    });
  }

  updateConfig(payload: Partial<WireGuardConfig>): Observable<WireGuardConfig> {
    return this.http.put<WireGuardConfig>(`${this.baseUrl}/api/config`, payload);
  }

  applyConfig(): Observable<ConfigApplyResult> {
    return this.http.post<ConfigApplyResult>(`${this.baseUrl}/api/config/apply`, {}).pipe(
      tap((res) => {
        if (res?.success) {
          this.pendingChanges.set([]);
        }
      })
    );
  }

  exportConfig(scope: ConfigExportScope = 'full'): Observable<Blob> {
    return this.http.get(`${this.baseUrl}/api/config/export`, {
      params: { scope },
      responseType: 'blob'
    });
  }

  importConfig(payload: unknown): Observable<{ success: boolean; scope?: ConfigExportScope }> {
    return this.http
      .post<{ success: boolean; scope?: ConfigExportScope }>(
        `${this.baseUrl}/api/config/import`,
        payload
      )
      .pipe(
        tap((res) => {
          if (res?.success) {
            this.pendingChanges.set([]);
          }
        })
      );
  }
}

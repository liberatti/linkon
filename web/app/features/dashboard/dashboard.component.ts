import { Component, OnInit, OnDestroy, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { MatCardModule } from '@angular/material/card';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatChipsModule } from '@angular/material/chips';
import { MatDividerModule } from '@angular/material/divider';
import { MatMenuModule } from '@angular/material/menu';
import { MatTableModule } from '@angular/material/table';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { MatTooltipModule } from '@angular/material/tooltip';
import { TranslatePipe, TranslateDirective } from '@ngx-translate/core';
import moment from 'moment';
import { ConfigService } from 'app/services/config.service';
import {
  DashboardSummaryResponse,
  ServicesStatusResponse,
  ServiceStatusState
} from 'app/models/config';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [
    CommonModule,
    RouterModule,
    MatCardModule,
    MatIconModule,
    MatButtonModule,
    MatChipsModule,
    MatDividerModule,
    MatMenuModule,
    MatTableModule,
    MatProgressSpinnerModule,
    MatTooltipModule,
    TranslatePipe,
    TranslateDirective
  ],
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.css']
})
export class DashboardComponent implements OnInit, OnDestroy {
  private configService = inject(ConfigService);

  readonly summary = signal<DashboardSummaryResponse | null>(null);
  readonly servicesStatus = signal<ServicesStatusResponse | null>(null);
  readonly servicesError = signal<boolean>(false);
  readonly loading = signal<boolean>(true);
  readonly isRefreshing = signal<boolean>(false);
  readonly error = signal<string | null>(null);
  readonly refreshIntervalSeconds = signal<number>(15);

  readonly currentRefreshLabelKey = computed<string>(() => {
    switch (this.refreshIntervalSeconds()) {
      case 5:
        return 'DASHBOARD.AUTO_REFRESH.5S';
      case 10:
        return 'DASHBOARD.AUTO_REFRESH.10S';
      case 15:
        return 'DASHBOARD.AUTO_REFRESH.15S';
      case 30:
        return 'DASHBOARD.AUTO_REFRESH.30S';
      case 60:
        return 'DASHBOARD.AUTO_REFRESH.60S';
      default:
        return 'DASHBOARD.AUTO_REFRESH.OFF';
    }
  });

  readonly peerColumns: string[] = [
    'name',
    'space_name',
    'local_ip',
    'status',
    'endpoint',
    'transfer',
    'last_connected_at'
  ];

  private pollInterval: ReturnType<typeof setInterval> | null = null;

  ngOnInit(): void {
    this.fetchMetrics(true);
    this.startAutoRefresh();
  }

  ngOnDestroy(): void {
    this.stopAutoRefresh();
  }

  onRefreshIntervalChange(seconds: number): void {
    this.refreshIntervalSeconds.set(seconds);
    this.startAutoRefresh();
  }

  private startAutoRefresh(): void {
    this.stopAutoRefresh();
    const intervalSec = this.refreshIntervalSeconds();
    if (intervalSec > 0) {
      this.pollInterval = setInterval(() => {
        this.fetchMetrics(false);
      }, intervalSec * 1000);
    }
  }

  private stopAutoRefresh(): void {
    if (this.pollInterval) {
      clearInterval(this.pollInterval);
      this.pollInterval = null;
    }
  }

  fetchMetrics(isInitial: boolean = false): void {
    if (isInitial) {
      this.loading.set(true);
    } else {
      this.isRefreshing.set(true);
    }
    this.error.set(null);
    this.servicesError.set(false);

    this.configService.getDashboardSummary().subscribe({
      next: (data: DashboardSummaryResponse) => {
        this.summary.set(data);
        if (data?.services) {
          this.servicesStatus.set(data.services);
        }
        this.loading.set(false);
        this.isRefreshing.set(false);
      },
      error: (err: any) => {
        console.error('[Dashboard] Error fetching dashboard summary:', err);
        this.servicesError.set(true);
        this.error.set(err?.message || 'Error loading dashboard data');
        this.loading.set(false);
        this.isRefreshing.set(false);
      }
    });
  }

  getServiceStatusKey(state?: ServiceStatusState): string {
    switch (state) {
      case 'running':
        return 'DASHBOARD.SERVICES.STATUS.RUNNING';
      case 'stopped':
        return 'DASHBOARD.SERVICES.STATUS.STOPPED';
      case 'disabled':
        return 'DASHBOARD.SERVICES.STATUS.DISABLED';
      case 'inactive':
      default:
        return 'DASHBOARD.SERVICES.STATUS.INACTIVE';
    }
  }

  formatBytes(bytes?: number): string {
    const val = Number(bytes || 0);
    if (val <= 0) return '0 B';
    const units = ['B', 'KB', 'MB', 'GB', 'TB'];
    const idx = Math.min(Math.floor(Math.log(val) / Math.log(1024)), units.length - 1);
    const num = val / Math.pow(1024, idx);
    return `${num >= 10 || idx === 0 ? num.toFixed(0) : num.toFixed(1)} ${units[idx]}`;
  }

  formatRelativeTime(isoDate?: string | null): string {
    if (!isoDate) return '-';
    return moment(isoDate).fromNow();
  }
}

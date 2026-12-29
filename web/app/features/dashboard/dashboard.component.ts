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
import { HealthService } from 'app/services/health.service';
import { ServicesStatusResponse, ServiceStatusState } from 'app/models/config';
import { DashboardMetrics } from 'app/models/health';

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
  private healthService = inject(HealthService);
  private configService = inject(ConfigService);

  readonly metrics = signal<DashboardMetrics | null>(null);
  readonly servicesStatus = signal<ServicesStatusResponse | null>(null);
  readonly servicesError = signal<boolean>(false);
  readonly loading = signal<boolean>(true);
  readonly isRefreshing = signal<boolean>(false);
  readonly error = signal<string | null>(null);
  readonly lastUpdated = signal<string>('');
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

  readonly agentColumns: string[] = [
    'space_id',
    'server',
    'status',
    'services_count',
    'uptime_seconds',
    'last_seen'
  ];

  readonly changesColumns: string[] = [
    'identifier',
    'version_num',
    'created_by',
    'created_at',
    'reason'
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
    this.configService.getServicesStatus().subscribe({
      next: (status: ServicesStatusResponse) => {
        this.servicesStatus.set(status);
        this.lastUpdated.set(moment().format('HH:mm:ss'));
      },
      error: (err: any) => {
        console.error('[Dashboard] Error fetching services status:', err);
        this.servicesError.set(true);
      }
    });

    // 300 seconds (5 min) for agent heartbeat timeout, 5 min for config changes
    this.healthService.getDashboardMetrics(300, 5).subscribe({
      next: (data: DashboardMetrics) => {
        this.metrics.set(data);
        this.lastUpdated.set(moment().format('HH:mm:ss'));
        this.loading.set(false);
        this.isRefreshing.set(false);
      },
      error: (err: any) => {
        console.error('[Dashboard] Error fetching metrics:', err);
        this.error.set(err?.message || 'Falha ao carregar dados do dashboard');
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

  formatRelativeTime(isoDate: string): string {
    if (!isoDate) return '-';
    return moment(isoDate).fromNow();
  }

  formatUptime(seconds?: number): string {
    if (seconds === undefined || seconds === null) return '-';
    const duration = moment.duration(seconds, 'seconds');
    const hours = Math.floor(duration.asHours());
    const mins = duration.minutes();
    const secs = duration.seconds();
    if (hours > 0) {
      return `${hours}h ${mins}m`;
    }
    if (mins > 0) {
      return `${mins}m ${secs}s`;
    }
    return `${secs}s`;
  }
}

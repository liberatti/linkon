export interface ComponentHealth {
  healthy: boolean;
  type?: string;
  host?: any;
  details?: string;
}

export interface SystemHealth {
  status: 'ok' | 'degraded' | 'unhealthy' | string;
  app_name: string;
  version: string;
  server_id: string;
  timestamp: string;
  components: {
    database: ComponentHealth;
    elasticsearch: ComponentHealth;
    agents?: {
      total: number;
      online: number;
      offline: number;
    };
    [key: string]: any;
  };
}

export interface AgentItem {
  project_id: string;
  server: string;
  version?: string;
  status?: string;
  is_online: boolean;
  services_count?: number;
  uptime_seconds?: number;
  ip_address?: string;
  details?: Record<string, any>;
  last_seen: string;
  created_at?: string;
}

export interface AgentSummary {
  total: number;
  online: number;
  offline: number;
  window_seconds?: number;
  items?: AgentItem[];
}

export interface RecentChangeItem {
  id: string;
  resource_id: string;
  identifier: string;
  server?: string;
  version_num: number;
  checksum: string;
  created_by: string;
  reason?: string;
  created_at: string;
  has_patch: boolean;
}

export interface ProjectSummary {
  total: number;
  active: number;
  inactive: number;
}

export interface ConfigurationSummary {
  total_resources: number;
  recent_changes_count: number;
  window_minutes: number;
  recent_changes?: RecentChangeItem[];
}

export interface DashboardMetrics {
  agents: AgentSummary;
  projects?: ProjectSummary;
  configurations: ConfigurationSummary;
  timestamp: string;
}

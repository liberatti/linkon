export interface WireGuardConfig {
  id?: string;
  endpoint: string;
  public_port: number;
  listen_port: number;
  server_address: string;
  dns?: string | null;
  persistent_keepalive: number;
  mtu?: number | null;
  wstunnel_enabled?: boolean;
  wstunnel_port?: number;
  wstunnel_url?: string | null;
  wstunnel_path_prefix?: string | null;
  updated_at?: string;
}

export interface ConfigApplyResult {
  success: boolean;
  logs: string[];
  rendered?: Record<string, any>;
}

export interface PendingChange {
  id?: string;
  name: string;
  updated_at?: string;
}

export interface PendingChangesResponse {
  data: PendingChange[];
  pending: string[];
  count: number;
}

export type ServiceStatusState = 'running' | 'stopped' | 'disabled' | 'inactive';

export interface ServiceRuntimeStatus {
  status: ServiceStatusState;
  running: boolean;
  enabled: boolean;
  port?: number;
  interface?: string;
  pid?: number | null;
}

export interface ServicesStatusResponse {
  wg_mode: 'native' | 'virtual' | string;
  services: {
    wireguard: ServiceRuntimeStatus;
    wstunnel: ServiceRuntimeStatus;
    userspace: ServiceRuntimeStatus;
  };
}

export interface DashboardPeerItem {
  id: string;
  name: string;
  space_id?: number;
  space_name: string;
  local_ip: string;
  transport_mode: 'direct' | 'wstunnel' | string;
  is_active: boolean;
  connected: boolean;
  remote_ip?: string | null;
  remote_port?: number | null;
  bytes_received: number;
  bytes_sent: number;
  last_connected_at?: string | null;
}

export interface DashboardSummaryResponse {
  peers: {
    total: number;
    online: number;
    offline: number;
    items: DashboardPeerItem[];
  };
  spaces: {
    total: number;
    active: number;
    inactive: number;
  };
  pending_changes: {
    count: number;
    items: PendingChange[];
  };
  services: ServicesStatusResponse;
  timestamp: string;
}

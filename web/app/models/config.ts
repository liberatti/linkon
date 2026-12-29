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

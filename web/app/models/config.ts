export interface WireGuardConfig {
  id?: string;
  endpoint: string;
  public_port: number;
  listen_port: number;
  server_address: string;
  dns?: string | null;
  persistent_keepalive: number;
  mtu?: number | null;
  updated_at?: string;
}

export interface ConfigApplyResult {
  success: boolean;
  logs: string[];
  rendered?: Record<string, any>;
}

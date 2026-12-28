export type PeerTransportMode = 'direct' | 'wstunnel';

export interface Peer {
  id: string;
  user_id?: string | null;
  space_id?: number;
  name: string;
  local_ip: string;
  public_key: string;
  preshared_key?: string | null;
  transport_mode?: PeerTransportMode;
  is_active: boolean;
  connected?: boolean;
  remote_ip?: string | null;
  remote_port?: number | null;
  last_connected_at?: string | null;
  created_at?: string;
  updated_at?: string;
}

export interface PeerCreateRequest {
  space_id: number;
  name: string;
  local_ip?: string;
  transport_mode?: PeerTransportMode;
  is_active?: boolean;
}

export interface PeerConfigBundle {
  mode: PeerTransportMode;
  preferred_mode?: PeerTransportMode;
  filename: string;
  config_content: string;
  direct_endpoint?: string;
  wstunnel_url?: string | null;
  wstunnel_port?: number | null;
  wstunnel_path_prefix?: string | null;
  wstunnel_command?: string | null;
  wstunnel_enabled: boolean;
}

export interface PeerSession {
  id: string;
  peer_id: string;
  remote_ip?: string | null;
  remote_port?: number | null;
  local_ip?: string | null;
  state?: string;
  created_at?: string;
  bytes_received: number;
  bytes_sent: number;
}

export interface PeerActiveSession {
  connected: boolean;
  remote_ip?: string | null;
  remote_port?: number | null;
  bytes_received: number;
  bytes_sent: number;
  last_connected_at?: string | null;
}

export interface PeerSessionsResponse {
  active: PeerActiveSession | null;
  history: PeerSession[];
}

export interface Peer {
  id: string;
  user_id?: string | null;
  space_id?: number;
  name: string;
  local_ip: string;
  public_key: string;
  preshared_key?: string | null;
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
  is_active?: boolean;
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

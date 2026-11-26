export interface AccessRule {
  id: string;
  space_id: number;
  src_peer_id: string;
  dst_peer_id: string;
  proto: 'tcp' | 'udp';
  port: number;
  created_by?: string;
  created_at?: string;
}

export interface AccessRuleCreateRequest {
  src_peer_id: string;
  dst_peer_id: string;
  proto: 'tcp' | 'udp';
  port: number;
}

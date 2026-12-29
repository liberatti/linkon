export type RuleType = 'routing' | 'service' | 'host';

export interface AccessRule {
  id: string;
  space_id: number;
  rule_type?: RuleType;
  src_peer_id?: string | null;
  dst_peer_id?: string | null;
  target_host?: string | null;
  proto: 'tcp' | 'udp';
  listen_port?: number | null;
  port: number;
  is_active?: boolean;
  created_by?: string;
  created_at?: string;
}

export interface AccessRuleCreateRequest {
  rule_type: RuleType;
  src_peer_id?: string | null;
  dst_peer_id?: string | null;
  target_host?: string | null;
  proto: 'tcp' | 'udp';
  listen_port?: number | null;
  port: number;
  is_active?: boolean;
}

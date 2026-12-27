export type RuleType = 'routing' | 'service';

export interface AccessRule {
  id: string;
  space_id: number;
  rule_type?: RuleType;
  src_peer_id?: string | null;
  dst_peer_id: string;
  proto: 'tcp' | 'udp';
  listen_port?: number | null;
  port: number;
  created_by?: string;
  created_at?: string;
}

export interface AccessRuleCreateRequest {
  rule_type: RuleType;
  src_peer_id?: string | null;
  dst_peer_id: string;
  proto: 'tcp' | 'udp';
  listen_port?: number | null;
  port: number;
}

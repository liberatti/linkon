---
name: wireguard-tunnel
description: Use when implementing or changing Linkon WireGuard tunnels, peer sessions, public ingress routing, ACME SSL/TLS certificates, or DNS orchestration.
---

# WireGuard Tunnel & Public Ingress Changes

1. Read `.agents/rules/wireguard-and-auth.md`, `.agents/rules/backend-architecture.md`,
   and `.agents/rules/secure-development.md`.
2. Inspect the relevant `api/model/`, `api/repository/`, `api/services/`, `api/tools/`,
   and `engine/` files before editing.
3. Keep WireGuard peer/session persistence in `api/repository/` (e.g.,
   `SessionRepository`, `PeerRepository`), tunnel/wstunnel orchestration in
   `api/services/` and `api/tools/` (`WireGuardTool`, `WstunnelTool`), and
   WireGuard/nftables config rendering in `engine/`.
4. Never hardcode WireGuard private keys, ACME account keys, or DNS provider tokens;
   use environment-driven settings in `config.py`.
5. Preserve both `direct` (standard UDP) and `wstunnel` (WebSocket) peer transport
   modes when modifying peer configuration generation or `wireguard_client.j2`.
6. Validate Python syntax (`python3 -m py_compile`), verify affected `docker-compose.yml`
   or `engine/` templates if modified, and report what was validated.

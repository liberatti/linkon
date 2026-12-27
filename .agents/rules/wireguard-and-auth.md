# WireGuard, Public Ingress, and JWT Authentication

## WireGuard & Ingress

- Linkon provisions WireGuard® tunnels (default UDP port `51820`), supports hybrid `direct` (UDP) and `wstunnel` (WebSocket on TCP port `8080` by default) transport modes per peer, and supports two runtime modes via `WG_MODE` in `config.py`: `native` (kernel `wg0` + `nftables`, requiring `NET_ADMIN`/`SYS_MODULE`) and `virtual` (Go userspace `linkon-wg-userspace` in `engine/userspace-wg/` via `VirtualWgTool`, requiring no `NET_ADMIN`/`sysctls`).
- Keep tunnel/peer state, IP allocation, `wstunnel` / `virtual-wg` process orchestration (`api/tools/wstunnel_tool.py`, `api/tools/virtual_wg_tool.py`), and template rendering cleanly separated between `api/services/`, `api/tools/`, and `engine/`.
- Containerized WireGuard operations require `NET_ADMIN` and `SYS_MODULE` capabilities and `net.ipv4.ip_forward=1` / `net.ipv4.conf.all.src_valid_mark=1` (as configured in `docker-compose.yml`).

## JWT Authentication & RBAC

- Authentication and authorization use local signed JWTs managed by `JWTManager` (`middleware/jwt_manager.py`) and `AuthService` (`api/services/auth_service.py`).
- Configuration is driven by `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_AUD`, and `JWT_EXPIRE` in `config.py` / environment variables.
- Protected endpoints must use `@has_any_authority(...)` (`middleware/base_controller.py`), which verifies token signature/expiration/audience and checks `authorities` / `role` claims (`superuser`, `admin`, `viewer`).

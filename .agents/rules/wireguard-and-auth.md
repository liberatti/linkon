# WireGuard, Public Ingress, and JWT Authentication

## WireGuard & Ingress

- Linkon provisions WireGuard® tunnels (default UDP port `51820`), supports hybrid `direct` (UDP) and `wstunnel` (WebSocket on TCP port `8080` by default) transport modes per peer, and enforces Space isolation via `nftables`.
- Keep tunnel/peer state, IP allocation, `wstunnel` process orchestration (`api/tools/wstunnel_tool.py`), and template rendering cleanly separated between `api/services/`, `api/tools/`, and `engine/`.
- Containerized WireGuard operations require `NET_ADMIN` and `SYS_MODULE` capabilities and `net.ipv4.ip_forward=1` / `net.ipv4.conf.all.src_valid_mark=1` (as configured in `docker-compose.yml`).

## JWT Authentication & RBAC

- Authentication and authorization use local signed JWTs managed by `JWTManager` (`middleware/jwt_manager.py`) and `AuthService` (`api/services/auth_service.py`).
- Configuration is driven by `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `JWT_AUD`, and `JWT_EXPIRE` in `config.py` / environment variables.
- Protected endpoints must use `@has_any_authority(...)` (`middleware/base_controller.py`), which verifies token signature/expiration/audience and checks `authorities` / `role` claims (`superuser`, `admin`, `viewer`).

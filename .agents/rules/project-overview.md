---
trigger: always_on
---

# LinkOn project overview and validation

## Technology

- Domain: WireGuard® overlay routing, hybrid UDP + WebSocket (`wstunnel`) transport, nftables Space isolation, and automated SSL/TLS.
- Backend: Python, Flask, Flask-RESTful, Marshmallow, and Flask-SocketIO.
- Persistence & Auth: DuckDB (`DuckDAO` in `middleware/repository/duck_db.py`) and local JWT authentication (`JWTManager`).
- Frontend: Angular standalone components, TypeScript, Angular Material (M3), RxJS, and `@ngx-translate/core`.
- Engine, Docs & Packaging: `engine/` templates/renderers, `.github/pages/` (VitePress), Docker & Docker Compose (with `NET_ADMIN`/`SYS_MODULE` capabilities for WireGuard).

Check the repository manifests for the versions and commands in use. Do not assume
that a feature in the latest upstream release is supported by this project.

## Validation

- For frontend changes, run `npm run build` from `web/`.
- For documentation changes in `.github/pages/`, run `npm run build` from `.github/pages/`.
- For backend changes, run relevant checks and tests that already exist. No Python
  test suite or lint command is currently configured in the repository.
- For engine and packaging changes, validate the affected Docker stage when the
  environment allows it. State any validation that was not performed.
- Prefer focused tests and preserve existing behavior. Do not add tooling unless the
  task requires it.

Follow `backend-architecture.md` for backend work, `frontend-guidelines.md` and
`internationalization.md` for UI work, and `secure-development.md` for security-
sensitive changes. Preserve API contracts when a change spans backend and frontend.

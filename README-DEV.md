# 🛠️ LinkOn Developer Guide

Internal architecture, local development, Go userspace WireGuard hub (`WG_MODE=virtual`), documentation builds, and the CI/CD release process.

For the product overview and quick deployment, see [README.md](README.md).

---

## 📂 Repository Structure

```text
linkon/
├── api/                        # Flask REST API, Gunicorn config, and orchestration
│   ├── controller/             # HTTP endpoints (auth, config, peer, space, user)
│   ├── model/                  # Marshmallow schemas, DTOs, enums
│   ├── repository/             # DuckDB DAOs and schema migrations (DuckDAO)
│   ├── services/               # Business logic (auth_service)
│   ├── tools/                  # Operational tools (wireguard_tool, wstunnel_tool, virtual_wg_tool, pki_tool)
│   ├── gunicorn_config.py      # Gunicorn worker lifecycle and 15s session sync scheduler
│   ├── gunicorn_controller.py  # Root-owned Unix-socket daemon for WireGuard/nftables (WG_MODE=native)
│   ├── routes.py               # Blueprint registration & SPA fallback
│   └── tasks.py                # DB schema initialization, seeding, and peer session sync
├── engine/                     # WireGuard, nftables, and userspace runtime
│   ├── templates/              # Jinja2 templates (wireguard_server.j2, wireguard_client.j2, nftables*.j2)
│   ├── userspace-wg/           # Go userspace WireGuard hub (WG_MODE=virtual)
│   ├── admin.py                # Dynamic nftables port synchronization
│   └── render.py               # Configuration rendering from DuckDB
├── middleware/                 # JWTManager, DuckDAO, auth decorators, logging, Socket.IO
├── web/                        # Angular 22 Admin Dashboard (Material M3, RxJS, ngx-translate)
│   ├── app/                    # Standalone components, services, guards, interceptors
│   └── assets/i18n/            # Translations (en_US.json, pt_BR.json)
├── .github/
│   ├── pages/                  # VitePress documentation site (GitHub Pages)
│   ├── workflows/              # CI/CD pipelines (develop, release, main-checks, pages, cleanup)
│   └── dependabot.yml          # Automated dependency updates
├── Dockerfile                  # Multi-stage build (frontend, Go userspace-wg, Python + wstunnel, USER 1000:1000)
├── docker-entrypoint.sh        # Runs gunicorn_controller.py + drops to wguser when root; execs directly when non-root
├── docker-compose.yml          # Local development stack with live-mounted sources
├── api.rest                    # Ready-to-run REST Client requests
├── cli.py                      # CLI entrypoints
├── config.py                   # Environment and runtime configuration
└── main.py                     # Application bootstrap
```

### Architectural Boundaries

- **Backend (`api/`)**: Dependencies flow downward: `controller` → `services` / `tools` → `repository` → `model`. SQL stays in `api/repository/` via `DuckDAO`, and schemas in `api/model/` perform no I/O.
- **Engine (`engine/`)**: `engine/templates/` and `engine/render.py` generate `wg0.conf`, `nftables.conf`, and client `.conf` files. `engine/userspace-wg/` provides the in-memory WireGuard Hub binary (`linkon-wg-userspace`) when `WG_MODE=virtual`.
- **Frontend (`web/`)**: Angular standalone components with Angular Material. Keep `web/assets/i18n/en_US.json` and `pt_BR.json` strictly synchronized whenever labels change.
- **Documentation (`.github/pages/`)**: VitePress static site with `en-US` (root) and `pt-BR` (`/pt/`) locales.

---

## 💻 Local Development

### 1. Local Stack (`docker-compose.yml`)

`docker-compose.yml` builds the image and mounts `api/`, `middleware/`, `engine/`, and `data/` for fast iteration. The image defaults to non-root (`USER 1000:1000`) for PaaS/`WG_MODE=virtual` compatibility; `docker-compose.yml` sets `user: "0:0"` for `WG_MODE=native` so `docker-entrypoint.sh` starts `gunicorn_controller.py` as `root` and drops Gunicorn to `wguser`:

```bash
docker compose up -d --build
```

For the userspace WireGuard runtime, use the dedicated non-root Compose file:

```bash
docker compose -f docker-compose-virtual.yml up -d --build
```

| Endpoint / Port | Purpose | Notes |
|---|---|---|
| `http://localhost:5000` | Web UI & REST API | Flask + Gunicorn (`gevent`) |
| `51820/udp` | WireGuard UDP Hub | Standard direct WireGuard endpoint |
| `8080/tcp` | `wstunnel` WebSocket server | Active when `wstunnel_enabled` is turned on in Settings |

Use [`api.rest`](api.rest) with the VS Code **REST Client** extension to exercise authentication, spaces, peers, rules, and config endpoints interactively.

### 2. Frontend (`web/`)

Requires Node.js 22+:

```bash
cd web
npm install --legacy-peer-deps
npm run build     # production build -> web/dist
npm start         # development server with live reload
```

### 3. Documentation Site (`.github/pages/`)

Built with **VitePress** (Node.js 22+):

```bash
cd .github/pages
npm ci
npm run dev       # local preview at http://127.0.0.1:5173/linkon/
npm run build     # production static build -> .github/pages/dist
```

### 4. Backend Linting & Syntax Check

Requires Python 3.12+:

```bash
pip install flake8 -r requirements.txt
flake8 . --exclude=web --count --select=E9,F63,F7,F82 --show-source --statistics
flake8 . --exclude=web --count --exit-zero --max-complexity=50 --max-line-length=256 --statistics
```

### 5. Userspace WireGuard Hub (`engine/userspace-wg/`)

Requires Go 1.24+:

```bash
cd engine/userspace-wg
go vet ./...
go build -o /tmp/linkon-wg-userspace .
```

When `WG_MODE=virtual` is set, [`VirtualWgTool`](api/tools/virtual_wg_tool.py) launches `linkon-wg-userspace` over a local Unix socket (`/tmp/linkon_wg_virtual.sock`), pushes active peers and intra-Space `routing` rules via `POST /sync`, and polls handshake/byte counters via `GET /dump`.

---

## 📦 Building Docker Images Locally

Validate the `Dockerfile` and build the multi-stage runtime image:

```bash
docker buildx build --check --target main .
docker buildx build --target main -t liberatti/linkon:dev .
```

---

## 🔄 Release and CI/CD

GitHub Actions workflows in `.github/workflows/` automate checks, builds, documentation, and releases:

```mermaid
flowchart LR
    A["Push to v*-rc / v*-fix"] --> B["CI / develop"]
    B --> C["Docker Hub: v*-rc / v*-fix"]
    A -. ".github/pages/**" .-> P["CI / documentation (Pages)"]
    C --> D["Pull request to main"]
    D --> M["CI / main checks"]
    D --> E["PR merged"]
    E --> F["CI / main"]
    F --> G["Docker Hub: vX.Y.Z and latest"]
    F --> H["Git tag & GitHub Release"]
    F --> I["Delete source branch & close milestone"]
```

### Release Candidates and Hotfixes (`develop-flow.yml`)

Runs on `push` or `pull_request` for `v*-rc` and `v*-fix` branches (for example `v0.0.1-rc`):

- **Lint:** `flake8` on Python 3.12.
- **Docker:** Multi-arch build (`linux/amd64`, `linux/arm64`) targeting stage `main`.
- **Pre-release tag:** On `push`, creates the multi-arch manifest on Docker Hub under the branch name without touching `latest`.

### Pull Request Validation (`main-checks.yml`)

Runs on pull requests targeting `main` to enforce `flake8` syntax/undefined-name checks before merge.

### Production Release (`release-flow.yml`)

Runs when a pull request from a `vX.Y.Z-rc` or `vX.Y.Z-fix` branch is merged into `main`:

- **Version:** `vX.Y.Z-rc` → `vX.Y.Z`; `vX.Y.Z-fix` → `vX.Y.Z-hotfix-YYYYMMDDHHMMSS`.
- **Docker:** Pushes the multi-arch image as `liberatti/linkon:<version>` and `latest`.
- **Release:** Generates release notes from the matching GitHub milestone, creates the Git tag and GitHub Release, deletes the source branch, and closes the milestone.

### Maintenance Workflows

- **`pages.yml`**: Builds and deploys `.github/pages/` to GitHub Pages on changes to `.github/pages/**` in `v*-rc` / `v*-fix` branches or manual dispatch.
- **`cleanup-cache.yml`**: Runs every 6 hours to prune Actions caches (> 1 day or > 512 MB), old artifacts (> 1 day), old workflow runs (> 7 days), and keeps at most the 3 latest releases.

---

## 🤝 Contributing

Contributions are warmly welcomed! Please open issues or submit pull requests against a `v*-rc` or `v*-fix` branch (or fork and target the active development branch).

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

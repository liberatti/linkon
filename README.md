# LinkOn 🌐

<p align="center">
  <strong>Hub-and-Spoke WireGuard® overlay routing, Space isolation with nftables, and hybrid UDP + WebSocket (wstunnel) connectivity.</strong>
</p>

<p align="center">
  <a href="https://liberatti.github.io/linkon/"><img src="https://img.shields.io/badge/docs-GitHub%20Pages-0ea5e9.svg?style=flat-square" alt="Documentation"></a>
  <a href="https://www.wireguard.com/"><img src="https://img.shields.io/badge/WireGuard-compatible-88171a.svg?style=flat-square" alt="WireGuard"></a>
  <a href="https://duckdb.org/"><img src="https://img.shields.io/badge/DuckDB-embedded-FFF000.svg?style=flat-square&logo=duckdb&logoColor=black" alt="DuckDB"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-green.svg?style=flat-square" alt="License"></a>
  <a href="README-DEV.md"><img src="https://img.shields.io/badge/guide-Developer%20Docs-6366f1.svg?style=flat-square" alt="Developer Guide"></a>
</p>

---

## 📖 Overview

**LinkOn** is an open-source WireGuard® Hub-and-Spoke overlay routing platform. It groups peers into isolated **Spaces** (`/24` subnets with default-`DROP` policies and granular TCP/UDP port allowlists) and supports both **standard direct UDP** and **WebSocket (`wstunnel`)** transports in a single container.

For internal architecture, local development, and CI/CD details, see the [Developer Guide (README-DEV.md)](README-DEV.md) or the [online documentation](https://liberatti.github.io/linkon/).

---

## ✨ Key Features

- 🔒 **Hub-and-Spoke WireGuard®**: Automated keypair & PresharedKey generation, IP allocation, and zero-downtime `wg syncconf` updates.
- 🛡️ **Space Isolation & `nftables`**: Strict per-Space `/24` segmentation with default-`DROP` forwarding and granular `routing` / `service` port rules.
- 🌐 **Hybrid UDP + WebSocket (`wstunnel`)**: Standard UDP (`51820/udp`) and `wstunnel` (`8080/tcp`, `ws://`/`wss://`) peers coexist on the same overlay.
- ☁️ **Native & Virtual Modes (`WG_MODE`)**: Run with kernel `wg0` + `nftables` (`native`) on VPS/Docker hosts, or 100% in userspace (`virtual`) without `NET_ADMIN`/`sysctls` on restricted PaaS platforms.
- ⚡ **Lightweight Core**: Python/Flask REST backend with embedded **DuckDB** persistence and real-time session tracking.
- 🎨 **Modern Angular 22 UI**: Angular Material (M3) dark-themed dashboard with full English (`en_US`) and Portuguese (`pt_BR`) localization.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Peers["🔒 WireGuard Peers (Spokes)"]
        PeerUDP["Peer (Standard UDP)"]
        PeerWS["Peer (wstunnel client)"]
    end

    subgraph LinkOn["⚡ LinkOn Container"]
        WST["wstunnel server (:8080/tcp)"]
        WG["WireGuard Hub (:51820/udp)\nWG_MODE=native (wg0 + nftables)\nOR WG_MODE=virtual (Go userspace)"]
        API["Flask API + DuckDB (:5000/tcp)"]

        WST -->|"127.0.0.1:51820/udp"| WG
        API -->|"apply / sync / dump"| WG
        API -->|"start / stop"| WST
    end

    PeerUDP <-->|"UDP :51820"| WG
    PeerWS <-->|"ws:// or wss:// :8080"| WST
```

### Backend Architecture (`api/`)

```text
api/
├── controller/    # REST API endpoints & request lifecycle (Flask MethodViews)
├── model/         # Validation schemas, DTOs & serializations (Marshmallow)
├── repository/    # DuckDB DAOs & persistence layer (DuckDAO)
├── services/      # Core business logic, DNS, IPXA & external integrations
└── tools/         # Workers: ACME certificate renewals, log rotation, cron jobs
```

---

## 🚀 Getting Started

### Prerequisites

- Docker & Docker Compose (or Python 3.11+ / Node.js 20+)
- Linux kernel with WireGuard support (`wireguard-tools`)

### Quick Start with Docker Compose

1. **Clone the repository:**
   ```bash
   git clone https://github.com/liberatti/linkon.git
   cd linkon
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your domain and secret keys
   ```

3. **Start the services:**
   ```bash
   docker compose up -d
   ```

4. **Access the Dashboard:**
   Open `http://localhost:5000` (or your configured domain) and sign in with the default administrator account (`admin` / `admin`). Change the default password immediately in production.

### Runtime & Transport Modes (`WG_MODE` & `wstunnel`)

Linkon supports two runtime modes via the `WG_MODE` environment variable and two per-peer transport modes:

| Aspect | `WG_MODE=native` (Default) | `WG_MODE=virtual` (Userspace) |
|---|---|---|
| **Engine** | Kernel `wg0` (`wg-quick`) + `nftables` | Go userspace Hub (`linkon-wg-userspace`, in-memory TUN + ACL) |
| **Container User** | `user: "0:0"` (entrypoint drops Gunicorn to `wguser` / `1000:1000`) | **Non-root `1000:1000` (image default)** |
| **Linux Capabilities** | Requires `NET_ADMIN`, `SYS_MODULE` | **None required** |
| **Sysctls** | `net.ipv4.ip_forward=1`, `src_valid_mark=1` | **None required** |
| **Direct UDP (`51820/udp`)** | Supported | Supported (if host exposes UDP) |
| **WebSocket (`wstunnel`, `8080/tcp`)** | Supported | **Recommended** (works over HTTP/WebSocket-only ingress) |
| **Peer-to-Peer Space Isolation** | Kernel `nftables` (`routing` rules) | Userspace ACL + conntrack (`routing` rules) |
| **External `service` Port Exposure** | Supported via `nftables` DNAT | Not available without host kernel routing |
| **Best suited for** | VPS, bare metal, full Docker hosts | Restricted PaaS (e.g. Northflank Free, container sandboxes) |

#### Example 1: `docker-compose.yml` for `WG_MODE=native` (VPS / Full Docker)

```yaml
services:
  app:
    image: liberatti/linkon:latest
    user: "0:0"
    environment:
      DATA_PATH: /data
      WG_MODE: native
      JWT_SECRET_KEY: "${JWT_SECRET_KEY:-}"
      JWT_ALGORITHM: "${JWT_ALGORITHM:-HS256}"
      JWT_AUD: "${JWT_AUD:-linkon}"
      JWT_EXPIRE: "${JWT_EXPIRE:-3600}"
    cap_add:
      - NET_ADMIN
      - SYS_MODULE
    sysctls:
      - net.ipv4.ip_forward=1
      - net.ipv4.conf.all.src_valid_mark=1
    ports:
      - "5000:5000"
      - "8080:8080"
      - "51820:51820/udp"
    volumes:
      - ./data:/data
```

#### Example 2: `docker-compose.yml` for `WG_MODE=virtual` (Non-root, No `NET_ADMIN` / `sysctls`)

Runs directly as the image's default non-root user (`1000:1000`), compatible with `runAsNonRoot` on Kubernetes and restricted PaaS platforms (such as Northflank Free):

```yaml
services:
  app:
    image: liberatti/linkon:latest
    environment:
      DATA_PATH: /data
      WG_MODE: virtual
      WSTUNNEL_PORT: "8080"
      WSTUNNEL_URL: "${WSTUNNEL_URL:-wss://your-app.example.com}"
      JWT_SECRET_KEY: "${JWT_SECRET_KEY:-}"
      JWT_ALGORITHM: "${JWT_ALGORITHM:-HS256}"
      JWT_AUD: "${JWT_AUD:-linkon}"
      JWT_EXPIRE: "${JWT_EXPIRE:-3600}"
    ports:
      - "5000:5000"
      - "8080:8080"
    volumes:
      - ./data:/data
```

Inside the Web UI, enable **WebSocket Tunnel (`wstunnel`)** in **Settings**, click **Apply Configuration**, and select **WebSocket (wstunnel)** when generating a peer's `.conf` to get both the `-wstunnel.conf` file and the `wstunnel client` command.

---

## 🔐 JWT Authentication & RBAC

Linkon uses built-in **JWT** authentication (`JWTManager` + `bcrypt` password hashing) and role-based access control (`authorities`: `superuser`, `admin`, `viewer`).

### Default Administrator Account

When starting with an empty database and no `/data/config.json` seed file, Linkon automatically provisions a default configuration, a `default` Space (`10.100.1.0/24`), and a `superuser` account:

- **Username:** `admin` (override with `ADMIN_USERNAME`)
- **Email:** `admin@linkon.local` (override with `ADMIN_EMAIL`)
- **Password:** `admin` (override with `ADMIN_PASSWORD`)

> Change the default administrator password immediately after first login in any non-local environment.

Configure the JWT parameters via environment variables (or `docker-compose.yml`):

- `JWT_SECRET_KEY`: Secret key used to sign and verify JWT tokens (if omitted, a random key is generated at startup via `secrets.token_urlsafe(32)`).
- `JWT_ALGORITHM`: Signing algorithm (default: `HS256`).
- `JWT_AUD`: Expected JWT audience claim (default: `linkon`).
- `JWT_EXPIRE`: Access token lifetime in seconds (default: `3600`).

Endpoints exposed under `/api/auth`:

- `POST /api/auth/register` — Register a new user and provision a default space.
- `POST /api/auth/login` — Authenticate with username/email and password.
- `POST /api/auth/refresh` — Renew access/refresh tokens.
- `GET /api/auth/me` — Retrieve the authenticated user profile.
- `POST /api/auth/logout` — Acknowledge client logout.

---

## 🛠️ Development

For repository layout, local frontend/backend/Go development, VitePress documentation builds, and CI/CD release workflows, see [README-DEV.md](README-DEV.md).

---

## 📄 License

This project is licensed under the [Apache 2.0 License](LICENSE).

*WireGuard is a registered trademark of Jason A. Donenfeld.*


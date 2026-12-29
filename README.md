# LinkOn 🌐

<p align="center">
  <strong>Self-hosted WireGuard® Hub-and-Spoke overlay with Space isolation, <code>nftables</code> policies, and hybrid UDP + WebSocket (<code>wstunnel</code>) transport — all in a single container.</strong>
</p>

<p align="center">
  <a href="https://liberatti.github.io/linkon/"><img src="https://img.shields.io/badge/docs-GitHub%20Pages-0ea5e9.svg?style=flat-square" alt="Documentation"></a>
  <a href="https://liberatti.github.io/linkon/guide/user-guide"><img src="https://img.shields.io/badge/guide-User%20Guide-2563eb.svg?style=flat-square" alt="User Guide"></a>
  <a href="https://www.wireguard.com/"><img src="https://img.shields.io/badge/WireGuard-compatible-88171a.svg?style=flat-square" alt="WireGuard"></a>
  <a href="https://duckdb.org/"><img src="https://img.shields.io/badge/DuckDB-embedded-FFF000.svg?style=flat-square&logo=duckdb&logoColor=black" alt="DuckDB"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache%202.0-green.svg?style=flat-square" alt="License"></a>
</p>

<p align="center">
  <img src=".github/pages/docs/public/assets/screenshots/02-dashboard.png" alt="LinkOn Dashboard" width="900">
</p>

---

## ✨ Why LinkOn?

- 🔒 **Zero-Touch WireGuard® Hub**: Automatic keypair, PresharedKey, and `/32` IP provisioning with zero-downtime `wg syncconf` reloads.
- 🛡️ **Isolated Spaces (`nftables` / ACL)**: Segment teams or environments into `/24` Spaces with default-`DROP` policies and granular TCP/UDP port allowlists.
- 🌐 **Works Behind Strict Firewalls (`wstunnel`)**: Standard UDP (`51820/udp`) and WebSocket (`8080/tcp`, `ws://`/`wss://`) peers coexist on the same overlay.
- ☁️ **Runs Anywhere (`WG_MODE`)**: Choose kernel `wg0` + `nftables` (`native`) on VPS/Docker, or 100% userspace non-root (`virtual`) on restricted PaaS without `NET_ADMIN` or `sysctls`.
- ⚡ **Single-Container Simplicity**: Python/Flask API, embedded DuckDB, built-in JWT + RBAC, and an Angular 22 UI (`en_US` / `pt_BR`) — no external database required.

---

## 🚀 Quick Start

```bash
git clone https://github.com/liberatti/linkon.git
cd linkon
ADMIN_USERNAME=admin ADMIN_PASSWORD=change-me docker compose up -d
```

Open **`http://localhost:5000`**, sign in with your initial admin credentials (defaults to `admin` / `admin` if unset), configure your **Public Endpoint** in **Settings**, and create your first **Peer**.

> Every peer can be exported as a **LinkOn Client** `.json` profile or a standard **WireGuard** `.conf` file.

---

## 🧭 Runtime Modes (`WG_MODE`)

| Mode | Engine | Privileges | Best For |
|---|---|---|---|
| **`native`** *(default)* | Kernel `wg0` + `nftables` | `NET_ADMIN`, `SYS_MODULE`, `ip_forward` | VPS, bare metal, standard Docker hosts |
| **`virtual`** | Go userspace Hub + ACL | **Non-root (`1000:1000`), none required** | Restricted PaaS (e.g. Northflank Free, Kubernetes `runAsNonRoot`) |

See [`docker-compose.yml`](docker-compose.yml) and the [Getting Started Guide](https://liberatti.github.io/linkon/guide/getting-started) for full `native` and `virtual` deployment examples.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    PeerUDP["Peer (UDP :51820)"] <--> WG["WireGuard Hub\n(native wg0 / virtual userspace)"]
    PeerWS["Peer (wstunnel :8080)"] <--> WST["wstunnel server"]
    WST -->|"127.0.0.1:51820/udp"| WG
    API["Flask API + DuckDB + Angular UI (:5000)"] -->|"apply / sync / dump"| WG
    API -->|"manage"| WST
```

---

## 📚 Documentation

- **[Getting Started](https://liberatti.github.io/linkon/guide/getting-started)** — Installation, `WG_MODE`, and environment variables (`ADMIN_USERNAME`, `ADMIN_PASSWORD`, `JWT_*`).
- **[User Guide](https://liberatti.github.io/linkon/guide/user-guide)** — Visual walkthrough of every screen and dialog.
- **[WebSocket Tunnel (`wstunnel`)](https://liberatti.github.io/linkon/guide/wstunnel)** — Running WireGuard over `ws://` / `wss://`.
- **[Developer Guide](README-DEV.md)** — Local backend/frontend/Go setup and CI/CD workflows.

---

## 📄 License

Licensed under the [Apache 2.0 License](LICENSE).  
*WireGuard is a registered trademark of Jason A. Donenfeld.*

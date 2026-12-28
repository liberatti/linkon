# Getting Started

## Running with Docker Compose

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD=change-me docker compose up -d --build
```

Default exposed ports:
- `5000/tcp`: Web UI & REST API
- `51820/udp`: Standard WireGuard UDP endpoint
- `8080/tcp`: `wstunnel` WebSocket server (when enabled in Settings)

## Runtime Modes (`WG_MODE`)

Linkon supports two runtime modes controlled by the `WG_MODE` environment variable:

| Aspect | `WG_MODE=native` (Default) | `WG_MODE=virtual` (Userspace) |
|---|---|---|
| **Engine** | Kernel `wg0` (`wg-quick`) + `nftables` | Go userspace Hub (`linkon-wg-userspace`, in-memory TUN + ACL) |
| **Container User** | `user: "0:0"` (entrypoint drops Gunicorn to `wguser` / `1000:1000`) | **Non-root `1000:1000` (image default)** |
| **Capabilities** | `NET_ADMIN`, `SYS_MODULE` | **None required** |
| **Sysctls** | `net.ipv4.ip_forward=1`, `src_valid_mark=1` | **None required** |
| **Direct UDP (`51820/udp`)** | Supported | Supported (when UDP is exposed) |
| **WebSocket (`wstunnel`, `8080/tcp`)** | Supported | **Recommended** |
| **Peer-to-Peer Space Rules** | `nftables` (`routing` rules) | Userspace ACL + conntrack (`routing` rules) |
| **External `service` Rules** | Supported via `nftables` | Not available |
| **Target Environment** | VPS, bare metal, standard Docker | Restricted PaaS (e.g. Northflank Free) |

### Deploying in `virtual` Mode (Non-root, No `NET_ADMIN`)

The Docker image defaults to non-root (`USER 1000:1000`), so in restricted PaaS environments (such as Northflank Free or Kubernetes with `runAsNonRoot`) where `cap_add`, `sysctls`, and public UDP ports are blocked, you can run directly without overriding `user`:

```yaml
environment:
  DATA_PATH: /data
  WG_MODE: virtual
  ADMIN_USERNAME: "${ADMIN_USERNAME:-}"
  ADMIN_PASSWORD: "${ADMIN_PASSWORD:-}"
  WSTUNNEL_PORT: "8080"
  WSTUNNEL_URL: "wss://your-app.example.com"
ports:
  - "5000:5000"
  - "8080:8080"
```

> For `WG_MODE=native` on VPS or standard Docker hosts, set `user: "0:0"` along with `cap_add: [NET_ADMIN, SYS_MODULE]` and the `sysctls` shown in `docker-compose.yml`. The entrypoint starts `gunicorn_controller.py` as `root` for WireGuard/`nftables` operations and drops Gunicorn to `wguser` (`1000:1000`).

Then enable **WebSocket Tunnel (wstunnel)** in **Settings**, click **Apply Configuration**, and open a peer's **Configuration** dialog in **Peers** to copy or download the **LinkOn Client** `.json` bundle or standard **WireGuard** `.conf` file.

## Initial Configuration

1. Open the Web UI (`http://localhost:5000`).
2. Sign in with the default administrator account created when no `/data/config.json` is present (`admin` / `admin`, email `admin@linkon.local`; customizable via `ADMIN_USERNAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`) and change the password in production.
3. Configure your **Public Endpoint** in **Settings**.
4. Use the `default` **Space** (or create a new one) and register your **Peers**.
5. Apply the configuration to start `wg0` and `nftables`.

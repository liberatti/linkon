# Getting Started

## Running with Docker Compose

```bash
docker compose up -d --build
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
| **Capabilities** | `NET_ADMIN`, `SYS_MODULE` | **None required** |
| **Sysctls** | `net.ipv4.ip_forward=1`, `src_valid_mark=1` | **None required** |
| **Direct UDP (`51820/udp`)** | Supported | Supported (when UDP is exposed) |
| **WebSocket (`wstunnel`, `8080/tcp`)** | Supported | **Recommended** |
| **Peer-to-Peer Space Rules** | `nftables` (`routing` rules) | Userspace ACL + conntrack (`routing` rules) |
| **External `service` Rules** | Supported via `nftables` | Not available |
| **Target Environment** | VPS, bare metal, standard Docker | Restricted PaaS (e.g. Northflank Free) |

### Deploying in `virtual` Mode (No `NET_ADMIN`)

In restricted PaaS environments where `cap_add`, `sysctls`, and public UDP ports are blocked:

```yaml
environment:
  DATA_PATH: /data
  WG_MODE: virtual
  WSTUNNEL_PORT: "8080"
  WSTUNNEL_URL: "wss://your-app.example.com"
ports:
  - "5000:5000"
  - "8080:8080"
```

Then enable **WebSocket Tunnel (wstunnel)** in **Settings**, click **Apply Configuration**, and select **WebSocket (wstunnel)** in **Peers** to copy the `wstunnel client` command and download the peer's `-wstunnel.conf`.

## Initial Configuration

1. Open the Web UI (`http://localhost:5000`).
2. Create an account and configure your **Public Endpoint** in **Settings**.
3. Create a **Space** and register your **Peers**.
4. Apply the configuration to start `wg0` and `nftables`.

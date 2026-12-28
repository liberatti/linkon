# WebSocket Tunnel (wstunnel)

LinkOn supports running `wstunnel server` inside the container alongside the standard WireGuard UDP listener (`51820/udp`).

> [!TIP]
> On restricted PaaS environments without `NET_ADMIN` or public UDP (e.g., Northflank Free), set `WG_MODE=virtual` and enable `wstunnel` so peer-to-peer overlay traffic runs over WebSocket (`ws://` / `wss://`) entirely in userspace.

## Server Setup

1. Go to **Settings** -> **WebSocket Tunnel (wstunnel)**.
2. Enable **wstunnel server**.
3. Set the **wstunnel TCP Port** (default `8080`) and **Public wstunnel URL** (e.g., `wss://vpn.yourdomain.com` behind a reverse proxy, or `ws://your-ip:8080`).
4. Save and click **Apply Configuration**.

## Client Setup

1. Open **Peers**, ensure the peer's transport mode is set to **WebSocket (wstunnel)**, and open the **Peer Configuration** dialog.
2. **LinkOn Client**: copy or download the generated `.json` bundle (contains `mode`, `config_content`, `direct_endpoint`, `wstunnel_url`, and `wstunnel_command`).
3. **Standard WireGuard Client**: switch the client selector to **WireGuard** to copy or download the `.conf` file (on Linux, the `wg-quick` command is also provided).

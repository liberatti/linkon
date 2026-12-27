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

1. Open **Peers** and click the download/config button on a peer.
2. Select **WebSocket (wstunnel)** as the transport mode.
3. Copy and run the generated `wstunnel client` command on your device.
4. Import and activate the downloaded `-wstunnel.conf` file in your WireGuard client (`Endpoint = 127.0.0.1:51820`, `MTU = 1280`).

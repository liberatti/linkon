# Getting Started

## Running with Docker Compose

```bash
docker compose up -d --build
```

Default exposed ports:
- `5000/tcp`: Web UI & REST API
- `51820/udp`: Standard WireGuard UDP endpoint
- `8080/tcp`: `wstunnel` WebSocket server (when enabled in Settings)

## Initial Configuration

1. Open the Web UI (`http://localhost:5000`).
2. Create an account and configure your **Public Endpoint** in **Settings**.
3. Create a **Space** and register your **Peers**.
4. Apply the configuration to start `wg0` and `nftables`.

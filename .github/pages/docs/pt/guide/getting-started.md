# Primeiros Passos

## Executando com Docker Compose

```bash
docker compose up -d --build
```

Portas expostas por padrão:
- `5000/tcp`: Interface Web e API REST
- `51820/udp`: Endpoint UDP padrão do WireGuard
- `8080/tcp`: Servidor WebSocket `wstunnel` (quando habilitado em Configurações)

## Modos de Execução (`WG_MODE`)

O LinkOn suporta dois modos de execução controlados pela variável de ambiente `WG_MODE`:

| Aspecto | `WG_MODE=native` (Padrão) | `WG_MODE=virtual` (Userspace) |
|---|---|---|
| **Engine** | `wg0` no kernel (`wg-quick`) + `nftables` | Hub Go em userspace (`linkon-wg-userspace`, TUN + ACL em memória) |
| **Capabilities** | `NET_ADMIN`, `SYS_MODULE` | **Nenhuma necessária** |
| **Sysctls** | `net.ipv4.ip_forward=1`, `src_valid_mark=1` | **Nenhum necessário** |
| **UDP Direto (`51820/udp`)** | Suportado | Suportado (se o host expuser UDP) |
| **WebSocket (`wstunnel`, `8080/tcp`)** | Suportado | **Recomendado** |
| **Regras Peer-to-Peer (Spaces)** | `nftables` (regras `routing`) | ACL + conntrack em userspace (regras `routing`) |
| **Exposição Externa (`service`)** | Suportada via `nftables` | Indisponível |
| **Ambiente Indicado** | VPS, bare metal, Docker completo | PaaS restrita (ex.: Northflank Free) |

### Deploy em modo `virtual` (sem `NET_ADMIN`)

Em plataformas PaaS onde `cap_add`, `sysctls` e portas UDP públicas são bloqueadas:

```yaml
environment:
  DATA_PATH: /data
  WG_MODE: virtual
  WSTUNNEL_PORT: "8080"
  WSTUNNEL_URL: "wss://sua-app.exemplo.com"
ports:
  - "5000:5000"
  - "8080:8080"
```

Em seguida, habilite o **Túnel WebSocket (wstunnel)** em **Configurações**, clique em **Aplicar Configuração** e selecione **WebSocket (wstunnel)** em **Peers** para copiar o comando `wstunnel client` e baixar o `.conf` do peer.

## Configuração Inicial

1. Acesse a interface web (`http://localhost:5000`).
2. Crie sua conta e defina o **Endpoint Público** em **Configurações**.
3. Crie um **Space** e cadastre seus **Peers**.
4. Clique em **Aplicar Configuração** para subir a interface `wg0` e as regras `nftables`.

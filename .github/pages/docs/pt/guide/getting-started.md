# Primeiros Passos

## Executando com Docker Compose

```bash
ADMIN_USERNAME=admin ADMIN_PASSWORD=sua-senha docker compose up -d --build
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
| **Usuário do Container** | `user: "0:0"` (entrypoint faz drop do Gunicorn para `wguser` / `1000:1000`) | **Não-root `1000:1000` (padrão da imagem)** |
| **Capabilities** | `NET_ADMIN`, `SYS_MODULE` | **Nenhuma necessária** |
| **Sysctls** | `net.ipv4.ip_forward=1`, `src_valid_mark=1` | **Nenhum necessário** |
| **UDP Direto (`51820/udp`)** | Suportado | Suportado (se o host expuser UDP) |
| **WebSocket (`wstunnel`, `8080/tcp`)** | Suportado | **Recomendado** |
| **Regras Peer-to-Peer (Spaces)** | `nftables` (regras `routing`) | ACL + conntrack em userspace (regras `routing`) |
| **Exposição Externa (`service`)** | Suportada via `nftables` | Indisponível |
| **Ambiente Indicado** | VPS, bare metal, Docker completo | PaaS restrita (ex.: Northflank Free) |

### Deploy em modo `virtual` (Não-root, sem `NET_ADMIN`)

A imagem Docker usa o usuário não-root (`USER 1000:1000`) por padrão. Em plataformas PaaS restritas (como Northflank Free ou Kubernetes com `runAsNonRoot`) onde `cap_add`, `sysctls` e portas UDP públicas são bloqueadas, basta executar sem sobrescrever `user`:

```yaml
environment:
  DATA_PATH: /data
  WG_MODE: virtual
  ADMIN_USERNAME: "${ADMIN_USERNAME:-}"
  ADMIN_PASSWORD: "${ADMIN_PASSWORD:-}"
  WSTUNNEL_PORT: "8080"
  WSTUNNEL_URL: "wss://sua-app.exemplo.com"
ports:
  - "5000:5000"
  - "8080:8080"
```

> Para `WG_MODE=native` em VPS ou Docker completo, defina `user: "0:0"` junto com `cap_add: [NET_ADMIN, SYS_MODULE]` e os `sysctls` configurados no `docker-compose.yml`. O entrypoint sobe o `gunicorn_controller.py` como `root` para gerenciar WireGuard/`nftables` e faz o drop do Gunicorn para `wguser` (`1000:1000`).

Em seguida, habilite o **Túnel WebSocket (wstunnel)** em **Configurações**, clique em **Aplicar Configuração** e abra o diálogo de **Configuração do Peer** em **Peers** para copiar ou baixar o bundle `.json` do **LinkOn Client** ou o arquivo `.conf` do **WireGuard**.

## Configuração Inicial

1. Acesse a interface web (`http://localhost:5000`).
2. Faça login com a conta administradora padrão criada quando não há `/data/config.json` (`admin` / `admin`, e-mail `admin@linkon.local`; configurável via `ADMIN_USERNAME`, `ADMIN_EMAIL` e `ADMIN_PASSWORD`) e altere a senha em produção.
3. Defina o **Endpoint Público** em **Configurações**.
4. Use o **Space** `default` (ou crie um novo) e cadastre seus **Peers**.
5. Clique em **Aplicar Configuração** para subir a interface `wg0` e as regras `nftables`.

# Túnel WebSocket (wstunnel)

O LinkOn suporta executar o `wstunnel server` dentro do próprio container em paralelo à porta UDP padrão do WireGuard (`51820/udp`).

> [!TIP]
> Em ambientes PaaS sem `NET_ADMIN` ou sem UDP público (ex.: Northflank Free), defina `WG_MODE=virtual` e habilite o `wstunnel` para que o tráfego overlay entre peers trafegue via WebSocket (`ws://` / `wss://`) totalmente em userspace.

## Configuração no Servidor

1. Acesse **Configurações** -> **Túnel WebSocket (wstunnel)**.
2. Habilite o **servidor wstunnel**.
3. Defina a **Porta TCP do wstunnel** (padrão `8080`) e a **URL Pública do wstunnel** (ex.: `wss://vpn.seudominio.com` atrás de proxy reverso, ou `ws://seu-ip:8080`).
4. Salve e clique em **Aplicar Configuração**.

## Configuração no Cliente

1. Acesse **Peers**, garanta que o modo de transporte do peer esteja em **WebSocket (wstunnel)** e abra o diálogo **Configuração do Peer**.
2. **LinkOn Client**: copie ou baixe o bundle `.json` gerado (contém `mode`, `config_content`, `direct_endpoint`, `wstunnel_url` e `wstunnel_command`).
3. **Cliente WireGuard padrão**: alterne o seletor de cliente para **WireGuard** para copiar ou baixar o arquivo `.conf` (no Linux, o comando `wg-quick` também é exibido).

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

1. Acesse **Peers** e clique no botão de configuração do peer.
2. Selecione o modo **WebSocket (wstunnel)**.
3. Copie e execute o comando `wstunnel client` exibido no dispositivo.
4. Importe e ative o arquivo `-wstunnel.conf` no cliente WireGuard (`Endpoint = 127.0.0.1:51820`, `MTU = 1280`).

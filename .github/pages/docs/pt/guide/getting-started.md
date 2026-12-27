# Primeiros Passos

## Executando com Docker Compose

```bash
docker compose up -d --build
```

Portas expostas por padrão:
- `5000/tcp`: Interface Web e API REST
- `51820/udp`: Endpoint UDP padrão do WireGuard
- `8080/tcp`: Servidor WebSocket `wstunnel` (quando habilitado em Configurações)

## Configuração Inicial

1. Acesse a interface web (`http://localhost:5000`).
2. Crie sua conta e defina o **Endpoint Público** em **Configurações**.
3. Crie um **Space** e cadastre seus **Peers**.
4. Clique em **Aplicar Configuração** para subir a interface `wg0` e as regras `nftables`.

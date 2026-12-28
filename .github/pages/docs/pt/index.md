---
layout: home
title: LinkOn — Plataforma de Roteamento Overlay WireGuard e wstunnel

hero:
  name: LinkOn
  text: Hub WireGuard Overlay & wstunnel
  tagline: Gerencie peers WireGuard, Spaces isolados com regras nftables e túneis híbridos UDP + WebSocket (wstunnel) em um único container.
  image:
    src: /assets/screenshots/02-dashboard.png
    alt: Dashboard do LinkOn
  actions:
    - theme: brand
      text: Primeiros Passos
      link: /pt/guide/getting-started
    - theme: alt
      text: WebSocket (wstunnel)
      link: /pt/guide/wstunnel

features:
  - title: Modo Nativo e Virtual (WG_MODE)
    details: Execute com wg0 no kernel + nftables (native) em VPS/Docker completo, ou 100% em userspace não-root (virtual) sem NET_ADMIN ou sysctls em PaaS restritas.
    link: /pt/guide/getting-started
    linkText: Comparar modos
  - title: Client WireGuard Nativo ou LinkOn
    details: Exporte arquivos .conf para clientes WireGuard nativos (Linux, macOS, Windows) ou perfis .json para o cliente customizado LinkOn com suporte nativo a wstunnel.
    link: /pt/guide/user-guide
    linkText: Ver configuração de clientes
  - title: Modo Híbrido UDP + WebSocket (wstunnel)
    details: Peers em UDP direto (51820/udp) e encapsulados via WebSocket (ws:// ou wss://) convivem na mesma rede overlay, atravessando firewalls restritivos.
    link: /pt/guide/wstunnel
    linkText: Configurar wstunnel
  - title: Isolamento por Spaces e Regras de Acesso
    details: Provisionamento automático de chaves/PSK, sub-redes /24 por Space com política padrão DROP e liberação granular de portas TCP/UDP.
    link: /pt/guide/user-guide
    linkText: Explorar Guia do Usuário
---

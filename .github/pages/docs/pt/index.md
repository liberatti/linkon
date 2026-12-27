---
layout: home
title: LinkOn — Plataforma de Roteamento Overlay WireGuard e wstunnel

hero:
  name: LinkOn
  text: Hub WireGuard Overlay & wstunnel
  tagline: Gerencie peers WireGuard, Spaces isolados com regras nftables e túneis híbridos UDP + WebSocket (wstunnel) em um único container.
  image:
    src: /assets/logo.png
    alt: LinkOn
  actions:
    - theme: brand
      text: Primeiros Passos
      link: /pt/guide/getting-started
    - theme: alt
      text: WebSocket (wstunnel)
      link: /pt/guide/wstunnel

features:
  - title: WireGuard Hub-and-Spoke
    details: Geração automática de chaves/PSK, alocação de IPs e sincronização sem queda de conexões.
  - title: Isolamento por Spaces e nftables
    details: Sub-redes /24 por Space com política padrão DROP e liberação granular de portas TCP/UDP.
  - title: Modo Híbrido UDP + wstunnel
    details: Peers em UDP padrão e encapsulados via WebSocket convivem juntos na mesma interface wg0.
---

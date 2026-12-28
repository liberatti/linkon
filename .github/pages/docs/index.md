---
layout: home
title: LinkOn — WireGuard Overlay Routing & wstunnel Platform

hero:
  name: LinkOn
  text: WireGuard Overlay & wstunnel Hub
  tagline: Manage WireGuard peers, isolated Spaces with nftables allowlists, and hybrid UDP + WebSocket (wstunnel) tunnels in a single container.
  image:
    src: /assets/screenshots/02-dashboard.png
    alt: LinkOn Dashboard
  actions:
    - theme: brand
      text: Getting Started
      link: /guide/getting-started
    - theme: alt
      text: WebSocket (wstunnel)
      link: /guide/wstunnel

features:
  - title: Native & Virtual Modes (WG_MODE)
    details: Run with kernel wg0 + nftables (native) on VPS/Docker hosts, or 100% userspace non-root (virtual) without NET_ADMIN or sysctls on restricted PaaS platforms.
    link: /guide/getting-started
    linkText: Compare modes
  - title: Native WireGuard or LinkOn Client
    details: Export standard .conf files for native WireGuard clients (Linux, macOS, Windows) or .json profiles for the custom LinkOn Client with built-in wstunnel support.
    link: /guide/user-guide
    linkText: View client setup
  - title: Hybrid UDP + WebSocket (wstunnel)
    details: Standard direct UDP (51820/udp) and WebSocket-encapsulated (ws:// or wss://) peers coexist seamlessly on the same overlay, even behind restrictive firewalls.
    link: /guide/wstunnel
    linkText: Configure wstunnel
  - title: Space Isolation & Access Rules
    details: Automated keypair/PSK provisioning, per-Space /24 subnets with default-DROP forwarding, and granular TCP/UDP port allowlists.
    link: /guide/user-guide
    linkText: Explore User Guide
---

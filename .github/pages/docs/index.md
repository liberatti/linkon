---
layout: home
title: LinkOn — WireGuard Overlay Routing & wstunnel Platform

hero:
  name: LinkOn
  text: WireGuard Overlay & wstunnel Hub
  tagline: Manage WireGuard peers, isolated Spaces with nftables allowlists, and hybrid UDP + WebSocket (wstunnel) tunnels in a single container.
  image:
    src: /assets/logo.png
    alt: LinkOn
  actions:
    - theme: brand
      text: Getting Started
      link: /guide/getting-started
    - theme: alt
      text: WebSocket (wstunnel)
      link: /guide/wstunnel

features:
  - title: Hub-and-Spoke WireGuard
    details: Automated keypair/PSK generation, IP allocation, and zero-downtime interface synchronization.
  - title: Space Isolation & nftables
    details: Per-Space /24 subnets with default-DROP forwarding and granular TCP/UDP port rules.
  - title: Hybrid UDP + wstunnel
    details: Standard direct UDP and WebSocket-encapsulated peers coexist seamlessly on the same wg0 interface.
---

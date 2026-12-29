"""Jinja2 template renderer for Linkon WireGuard and nftables configurations."""

import ipaddress
import os
import re
import socket
from typing import Any, Dict, List, Optional

from jinja2 import Environment, FileSystemLoader

from api.repository.peer_repository import PeerRepository
from api.repository.rule_repository import RuleRepository
from api.repository.space_repository import SpaceRepository
from middleware.logging_manager import logger

TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
OVERLAY_SUPERNET = ipaddress.IPv4Network("10.100.0.0/16")


def _get_jinja_env() -> Environment:
    """Create Jinja2 Environment pointing to engine/templates."""
    return Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


def _render_template_to_file(
    template_name: str, output_path: str, context: Dict[str, Any]
) -> str:
    """Render a Jinja2 template with context, write to output_path, and return content."""
    env = _get_jinja_env()
    rendered = env.get_template(template_name).render(context)
    rendered = re.sub(r"\n[ \t]*\n([ \t]*\n)+", "\n\n", rendered)
    if rendered and not rendered.endswith("\n"):
        rendered += "\n"
    parent = os.path.dirname(output_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(rendered)
    logger.info(f"Rendered {template_name} -> {output_path}")
    return rendered


def validate_same_space(src_ip: str, dst_ip: str) -> ipaddress.IPv4Network:
    """Validate that src_ip and dst_ip are distinct IPs in the same /24 Space inside 10.100.0.0/16."""
    src = ipaddress.IPv4Address(src_ip)
    dst = ipaddress.IPv4Address(dst_ip)
    if src not in OVERLAY_SUPERNET or dst not in OVERLAY_SUPERNET:
        raise ValueError(
            f"IPs must belong to {OVERLAY_SUPERNET}: got src={src_ip}, dst={dst_ip}"
        )
    if src == dst:
        raise ValueError(f"Source and destination IP cannot be identical: {src_ip}")

    src_space = ipaddress.IPv4Network(f"{src}/24", strict=False)
    dst_space = ipaddress.IPv4Network(f"{dst}/24", strict=False)
    if src_space != dst_space:
        raise ValueError(
            f"Cross-Space communication forbidden: {src_ip} ({src_space}) != {dst_ip} ({dst_space})"
        )
    return src_space


def render_wireguard_server(
    context: Dict[str, Any], output_path: str = "/etc/wireguard/wg0.conf"
) -> str:
    """Render the Hub-and-Spoke WireGuard server configuration (wg0.conf)."""
    return _render_template_to_file("wireguard_server.j2", output_path, context)


def render_wireguard_client(
    context: Dict[str, Any], output_path: str
) -> str:
    """Render a Spoke (client) WireGuard configuration file."""
    return _render_template_to_file("wireguard_client.j2", output_path, context)


def render_nftables(
    context: Optional[Dict[str, Any]] = None, output_path: str = "/etc/nftables.conf"
) -> str:
    """Render the base nftables.conf policy for WireGuard isolation."""
    return _render_template_to_file("nftables.j2", output_path, context or {})


def _resolve_target_ipv4(target_host: str) -> Optional[str]:
    """Resolve an IPv4 address or hostname (e.g. Docker service or host.docker.internal) to IPv4."""
    host = (target_host or "").strip()
    if not host:
        return None
    try:
        return str(ipaddress.IPv4Address(host))
    except ValueError:
        pass
    try:
        resolved = socket.gethostbyname(host)
        return str(ipaddress.IPv4Address(resolved))
    except (OSError, ValueError) as exc:
        logger.warning(f"[nftables] Unable to resolve host rule target '{host}' to IPv4: {exc}")
        return None


def render_nftables_ports(
    rules: List[Dict[str, Any]],
    output_path: str = "/etc/nftables.d/linkon_ports.nft",
    spaces: Optional[List[Dict[str, Any]]] = None,
    hub_ip: str = "10.100.0.1",
) -> str:
    """Validate intra-Space rules and render the modular nftables port allowlist."""
    tcp_rules: List[Dict[str, Any]] = []
    udp_rules: List[Dict[str, Any]] = []
    service_rules: List[Dict[str, Any]] = []
    host_rules: List[Dict[str, Any]] = []
    grouped: Dict[Any, Dict[str, Any]] = {}

    if spaces:
        for space in spaces:
            space_id = space.get("id")
            if space_id is None:
                continue
            grouped[space_id] = {
                "space_id": space_id,
                "space_name": space.get("name") or f"space_{space_id}",
                "space_cidr": str(
                    space.get("cidr")
                    or space.get("subnet")
                    or f"10.100.{space_id}.0/24"
                ),
                "tcp_rules": [],
                "udp_rules": [],
            }

    for rule in rules:
        rule_type = str(rule.get("rule_type") or "routing").strip().lower()
        proto = str(rule.get("proto", "tcp")).strip().lower()
        port = int(rule["port"])

        if not (1 <= port <= 65535):
            raise ValueError(f"Invalid port number: {port}")
        if proto not in ("tcp", "udp"):
            raise ValueError(
                f"Unsupported protocol '{proto}' (expected 'tcp' or 'udp')"
            )

        if rule_type == "host":
            listen_port = int(rule.get("listen_port") or port)
            if not (1 <= listen_port <= 65535):
                raise ValueError(f"Invalid listen port number: {listen_port}")
            target_ip = _resolve_target_ipv4(str(rule.get("target_host") or ""))
            if not target_ip:
                continue
            raw_src_ip = str(rule.get("src_ip") or "").strip()
            if raw_src_ip:
                src_match = str(ipaddress.IPv4Address(raw_src_ip))
            else:
                raw_cidr = str(rule.get("space_cidr") or "").strip()
                if not raw_cidr:
                    continue
                src_match = str(ipaddress.IPv4Network(raw_cidr, strict=False))
            host_rules.append(
                {
                    "src_match": src_match,
                    "hub_ip": str(ipaddress.IPv4Address(rule.get("hub_ip") or hub_ip)),
                    "proto": proto,
                    "listen_port": listen_port,
                    "target_ip": target_ip,
                    "port": port,
                }
            )
            continue

        dst_ip = str(rule["dst_ip"]).strip()

        if rule_type == "service":
            listen_port = int(rule.get("listen_port") or port)
            if not (1 <= listen_port <= 65535):
                raise ValueError(f"Invalid listen port number: {listen_port}")
            ipaddress.IPv4Address(dst_ip)
            service_rules.append(
                {
                    "dst_ip": dst_ip,
                    "proto": proto,
                    "listen_port": listen_port,
                    "port": port,
                }
            )
            continue

        src_ip = str(rule["src_ip"]).strip()
        space_net = validate_same_space(src_ip, dst_ip)

        expected_cidr = rule.get("space_cidr")
        if expected_cidr:
            expected_net = ipaddress.IPv4Network(str(expected_cidr), strict=False)
            if space_net != expected_net:
                raise ValueError(
                    f"Rule IPs ({src_ip}, {dst_ip}) do not belong to Space CIDR {expected_net}"
                )

        entry = {"src_ip": src_ip, "dst_ip": dst_ip, "port": port}
        space_id = rule.get("space_id")
        if space_id is not None:
            grp = grouped.setdefault(
                space_id,
                {
                    "space_id": space_id,
                    "space_name": rule.get("space_name") or f"space_{space_id}",
                    "space_cidr": str(expected_cidr or space_net),
                    "tcp_rules": [],
                    "udp_rules": [],
                },
            )
            if proto == "tcp":
                grp["tcp_rules"].append(entry)
            else:
                grp["udp_rules"].append(entry)
        else:
            if proto == "tcp":
                tcp_rules.append(entry)
            else:
                udp_rules.append(entry)

    return _render_template_to_file(
        "nftables_ports.j2",
        output_path,
        {
            "space_groups": list(grouped.values()) if grouped else None,
            "tcp_rules": tcp_rules,
            "udp_rules": udp_rules,
            "service_rules": service_rules,
            "host_rules": host_rules,
            "ports_conf_path": output_path,
        },
    )


def _space_gateway_address(subnet: Optional[str]) -> Optional[str]:
    """Return the first usable host IP with prefix (e.g. 10.100.1.1/24) for a Space subnet."""
    if not subnet:
        return None
    try:
        net = ipaddress.IPv4Network(subnet, strict=False)
        if net.num_addresses < 4:
            return None
        return f"{net.network_address + 1}/{net.prefixlen}"
    except ValueError:
        return None


def render_from_db(
    wg_dir: str = "/etc/wireguard",
    nftables_conf_path: str = "/etc/nftables.conf",
    ports_conf_path: str = "/etc/nftables.d/linkon_ports.nft",
    server_private_key: str = "",
    server_public_key: str = "",
    endpoint: str = "localhost:51820",
    listen_port: int = 51820,
    server_address: str = "10.100.0.1/16",
) -> Dict[str, Any]:
    """
    Read Spaces, Peers (with WireGuard + SSL keys), and Rules from DuckDB
    and persist all WireGuard configs, SSL key/cert files, and nftables policies to disk.
    """
    with SpaceRepository() as space_repo:
        spaces_raw = space_repo.get_all().get("data", [])
    with PeerRepository() as peer_repo:
        peers_raw = peer_repo.get_all().get("data", [])
    with RuleRepository() as rule_repo:
        rules_raw = rule_repo.get_all().get("data", [])

    spaces_by_id = {s["id"]: s for s in spaces_raw if s.get("id") is not None}
    peers_by_id = {p["id"]: p for p in peers_raw if p.get("id") is not None}

    clients_dir = os.path.join(wg_dir, "clients")
    server_peers: List[Dict[str, Any]] = []
    client_files: List[str] = []

    for peer in peers_raw:
        if peer.get("is_active") is False:
            continue
        space = spaces_by_id.get(peer.get("space_id"), {})
        space_name = space.get("name") or "default"
        space_cidr = space.get("subnet") or str(
            ipaddress.IPv4Network(f"{peer['local_ip']}/24", strict=False)
        )

        server_peers.append(
            {
                "name": peer["name"],
                "space_name": space_name,
                "space_cidr": space_cidr,
                "public_key": peer["public_key"],
                "preshared_key": peer.get("preshared_key"),
                "ip": peer["local_ip"],
            }
        )

        if peer.get("private_key") and server_public_key:
            client_path = os.path.join(clients_dir, f"{peer['name']}.conf")
            render_wireguard_client(
                {
                    "peer_name": peer["name"],
                    "space_name": space_name,
                    "space_cidr": space_cidr,
                    "client_ip": peer["local_ip"],
                    "client_private_key": peer["private_key"],
                    "server_public_key": server_public_key,
                    "server_ip": server_address.split("/")[0],
                    "preshared_key": peer.get("preshared_key"),
                    "endpoint": endpoint,
                },
                output_path=client_path,
            )
            os.chmod(client_path, 0o600)
            client_files.append(client_path)

    server_addresses: List[str] = [server_address]
    seen_server_ips = {server_address.split("/")[0]}
    for s in spaces_raw:
        gw_addr = _space_gateway_address(
            s.get("subnet") or f"10.100.{s['id']}.0/24"
        )
        if gw_addr:
            gw_ip = gw_addr.split("/")[0]
            if gw_ip not in seen_server_ips:
                seen_server_ips.add(gw_ip)
                server_addresses.append(gw_addr)

    wg0_path = os.path.join(wg_dir, "wg0.conf")
    render_wireguard_server(
        {
            "server_address": server_address,
            "server_addresses": server_addresses,
            "listen_port": listen_port,
            "private_key": server_private_key,
            "nftables_conf_path": nftables_conf_path,
            "peers": server_peers,
        },
        output_path=wg0_path,
    )
    os.chmod(wg0_path, 0o600)

    nft_spaces = [
        {
            "id": s["id"],
            "name": s["name"],
            "cidr": s.get("subnet") or f"10.100.{s['id']}.0/24",
            "owner_id": s.get("owner_id"),
        }
        for s in spaces_raw
    ]
    render_nftables(
        {"spaces": nft_spaces, "ports_conf_path": ports_conf_path},
        output_path=nftables_conf_path,
    )

    nft_rules: List[Dict[str, Any]] = []
    hub_ip = server_address.split("/")[0]
    for r in rules_raw:
        if r.get("is_active") is False:
            continue
        rule_type = r.get("rule_type") or "routing"
        space = spaces_by_id.get(r.get("space_id"))
        if not space:
            continue
        if rule_type == "host":
            target_host = str(r.get("target_host") or "").strip()
            if not target_host:
                continue
            src_peer = peers_by_id.get(r.get("src_peer_id")) if r.get("src_peer_id") else None
            if r.get("src_peer_id") and not src_peer:
                continue
            nft_rules.append(
                {
                    "rule_type": "host",
                    "space_id": space["id"],
                    "space_name": space["name"],
                    "space_cidr": space.get("subnet") or f"10.100.{space['id']}.0/24",
                    "src_ip": src_peer["local_ip"] if src_peer else None,
                    "hub_ip": hub_ip,
                    "target_host": target_host,
                    "proto": r.get("proto", "tcp"),
                    "listen_port": int(r.get("listen_port") or r["port"]),
                    "port": int(r["port"]),
                }
            )
            continue

        dst_peer = peers_by_id.get(r.get("dst_peer_id"))
        if not dst_peer:
            continue
        if rule_type == "service":
            nft_rules.append(
                {
                    "rule_type": "service",
                    "space_id": space["id"],
                    "space_name": space["name"],
                    "space_cidr": space.get("subnet"),
                    "dst_ip": dst_peer["local_ip"],
                    "proto": r.get("proto", "tcp"),
                    "listen_port": int(r.get("listen_port") or r["port"]),
                    "port": int(r["port"]),
                }
            )
            continue

        src_peer = peers_by_id.get(r.get("src_peer_id"))
        if not src_peer:
            continue
        nft_rules.append(
            {
                "rule_type": "routing",
                "space_id": space["id"],
                "space_name": space["name"],
                "space_cidr": space.get("subnet")
                or str(ipaddress.IPv4Network(f"{src_peer['local_ip']}/24", strict=False)),
                "src_ip": src_peer["local_ip"],
                "dst_ip": dst_peer["local_ip"],
                "proto": r.get("proto", "tcp"),
                "port": int(r["port"]),
            }
        )

    render_nftables_ports(
        nft_rules,
        output_path=ports_conf_path,
        spaces=nft_spaces,
        hub_ip=hub_ip,
    )

    return {
        "wg0": wg0_path,
        "clients": client_files,
        "nftables": nftables_conf_path,
        "nftables_ports": ports_conf_path,
        "server_addresses": server_addresses,
    }

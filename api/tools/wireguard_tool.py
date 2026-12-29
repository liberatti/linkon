"""Utility routines for WireGuard seeding, peer provisioning, and nftables orchestration."""

import json
import os
import shutil
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import config
from api.gunicorn_controller import run_ctl_action
from api.model.config_model import ConfigSchema
from api.repository.config_repository import ChangeRepository, ConfigRepository
from api.repository.peer_repository import PeerRepository
from api.repository.rule_repository import RuleRepository
from api.repository.session_repository import SessionRepository
from api.repository.space_repository import (
    SpaceMembershipRepository,
    SpaceRepository,
)
from api.repository.user_repository import UserRepository
from api.services.auth_service import AuthService
from api.tools.pki_tool import PKITool
from api.tools.virtual_wg_tool import VirtualWgTool
from api.tools.wstunnel_tool import WstunnelTool
from engine.admin import sync_nftables_ports
from engine.render import render_from_db, render_nftables_ports
from middleware.common_utils import gen_random_string
from middleware.logging_manager import logger


class WireGuardTool:
    """Utility class for WireGuard seed loading, provisioning, and nftables sync."""

    @staticmethod
    def resolve_seed_path() -> Optional[str]:
        """Resolve the seed config.json path, checking /data/config.json and DB_PATH."""
        candidates = [
            "/data/config.json",
            os.path.join(config.DB_PATH, "config.json"),
        ]
        for path in candidates:
            if os.path.isfile(path):
                return path
        return None

    @staticmethod
    def apply_nftables_rules(nft_rules: List[Dict[str, Any]]) -> None:
        """Apply intra-Space nftables rules or sync virtual userspace ACL when WG_MODE=virtual."""
        if config.WG_MODE == "virtual":
            WireGuardTool.apply_server_config()
            return
        if not nft_rules:
            return
        ports_conf_path = os.environ.get(
            "NFTABLES_PORTS_PATH", "/etc/nftables.d/linkon_ports.nft"
        )
        if shutil.which("nft"):
            table_check = run_ctl_action(
                "nft_list_table",
                fallback_cmd=["nft", "list", "table", "inet", "linkon_wg"],
            )
            if table_check.returncode == 0:
                sync_nftables_ports(nft_rules, ports_conf_path=ports_conf_path)
            else:
                render_nftables_ports(nft_rules, output_path=ports_conf_path)
                logger.info(
                    f"Rendered {len(nft_rules)} rule(s) to {ports_conf_path} (table inet linkon_wg not yet loaded)"
                )
        else:
            fallback_path = os.path.join(config.DB_PATH, "nftables", "linkon_ports.nft")
            render_nftables_ports(nft_rules, output_path=fallback_path)
            logger.warning(
                f"'nft' binary not found; rendered {len(nft_rules)} rule(s) to {fallback_path}"
            )

    @classmethod
    def seed_from_config(cls, seed_path: str) -> None:
        """Seed DuckDB tables from config.json when the database is initially empty."""
        with open(seed_path, "r", encoding="utf-8") as f:
            seed_data: Dict[str, Any] = json.load(f)
        cls.seed_from_data(seed_data, source=seed_path)

    @classmethod
    def seed_default(cls) -> None:
        """Seed DuckDB with default config, admin superuser, and default space when no config.json exists."""
        admin_username = (os.environ.get("ADMIN_USERNAME") or config.ADMIN_USERNAME or "admin").strip() or "admin"
        admin_email = (os.environ.get("ADMIN_EMAIL") or config.ADMIN_EMAIL or "admin@linkon.local").strip().lower() or "admin@linkon.local"
        admin_password = os.environ.get("ADMIN_PASSWORD") or config.ADMIN_PASSWORD or "admin"
        wstunnel_url = (os.environ.get("WSTUNNEL_URL") or "").strip() or None
        raw_wstunnel_port = (os.environ.get("WSTUNNEL_PORT") or "8080").strip()
        wstunnel_port = int(raw_wstunnel_port) if raw_wstunnel_port.isdigit() else 8080

        default_data: Dict[str, Any] = {
            "config": {
                "endpoint": (os.environ.get("WG_ENDPOINT") or "localhost").strip(),
                "public_port": 51820,
                "listen_port": 51820,
                "server_address": "10.100.0.1/16",
                "dns": None,
                "persistent_keepalive": 25,
                "mtu": 1420,
                "wstunnel_enabled": config.WG_MODE == "virtual" or bool(wstunnel_url),
                "wstunnel_port": wstunnel_port,
                "wstunnel_url": wstunnel_url,
            },
            "users": [
                {
                    "username": admin_username,
                    "email": admin_email,
                    "password": admin_password,
                    "first_name": "Admin",
                    "last_name": "Linkon",
                    "role": "superuser",
                    "authorities": ["superuser", "admin"],
                    "is_active": True,
                }
            ],
            "spaces": [
                {
                    "name": "default",
                    "description": "Default Linkon Space",
                    "subnet": "10.100.1.0/24",
                    "owner": admin_username,
                    "members": [],
                }
            ],
        }
        cls.seed_from_data(default_data, source="default install")

    @classmethod
    def seed_from_data(cls, seed_data: Dict[str, Any], source: str = "config.json") -> None:
        """Seed DuckDB tables and server WireGuard keys from a config.json dictionary."""
        seed_cfg = seed_data.get("config")
        if isinstance(seed_cfg, dict):
            server_keys = seed_cfg.get("server_keys")
            if (
                isinstance(server_keys, dict)
                and server_keys.get("private_key")
                and server_keys.get("public_key")
            ):
                PKITool.set_server_wireguard_keypair(
                    server_keys["private_key"], server_keys["public_key"]
                )
            with ConfigRepository() as cfg_repo:
                if not cfg_repo.get_active():
                    cfg_payload = ConfigSchema().load(seed_cfg)
                    cfg_repo.save_active(cfg_payload)
                    logger.info(f"Seeded global config from {source}")

        user_ids_by_username: Dict[str, str] = {}

        with UserRepository() as user_repo:
            for user in seed_data.get("users", []):
                username = str(user.get("username", "")).strip()
                email = str(user.get("email", "")).strip().lower()
                if not username or not email:
                    continue

                existing = user_repo.get_by_username(username) or user_repo.get_by_email(email)
                if existing:
                    user_ids_by_username[username] = existing["id"]
                    continue

                password_hash = user.get("password_hash") or AuthService.hash_password(
                    user.get("password") or "admin"
                )
                role = user.get("role", "admin")
                authorities = user.get("authorities") or [role]
                uid = user_repo.persist(
                    {
                        "username": username,
                        "email": email,
                        "password_hash": password_hash,
                        "first_name": user.get("first_name"),
                        "last_name": user.get("last_name"),
                        "role": role,
                        "authorities": authorities,
                        "is_active": user.get("is_active", True),
                    }
                )
                user_ids_by_username[username] = uid
                logger.info(f"Seeded user '{username}' from {source}")

        now = datetime.now(timezone.utc).isoformat()
        space_ids_by_name: Dict[str, Any] = {}
        with SpaceRepository() as space_repo, SpaceMembershipRepository() as spm_repo:
            for space in seed_data.get("spaces", []):
                name = str(space.get("name", "")).strip()
                if not name:
                    continue
                existing_space = space_repo.get_by_name(name)
                if existing_space:
                    space_ids_by_name[name] = existing_space["id"]
                    continue

                owner_username = space.get("owner")
                owner_id = user_ids_by_username.get(owner_username) if owner_username else None
                spk = space_repo.persist(
                    {
                        "name": name,
                        "description": space.get("description"),
                        "subnet": space.get("subnet"),
                        "owner_id": owner_id,
                        "created_at": now,
                        "updated_at": now,
                    }
                )
                space_ids_by_name[name] = spk
                if owner_id:
                    spm_repo.persist(
                        {
                            "space": {"id": spk},
                            "user": {"id": owner_id},
                            "role": "owner",
                        }
                    )
                for member_username in space.get("members", []):
                    member_id = user_ids_by_username.get(member_username)
                    if member_id and member_id != owner_id:
                        spm_repo.persist(
                            {
                                "space": {"id": spk},
                                "user": {"id": member_id},
                                "role": "member",
                            }
                        )
                logger.info(f"Seeded space '{name}' from {source}")

        seeded_peers = []
        for space in seed_data.get("spaces", []):
            space_name = str(space.get("name", "")).strip()
            for peer in space.get("peers", []):
                seeded_peers.append({**peer, "space": space_name})
        for peer in seed_data.get("peers", []):
            seeded_peers.append(peer)

        peer_by_name: Dict[str, Dict[str, Any]] = {}
        with PeerRepository() as peer_repo, SessionRepository() as session_repo:
            for peer in seeded_peers:
                peer_name = str(peer.get("name") or "").strip()
                if not peer_name:
                    continue

                local_ip = peer.get("local_ip")
                space_id = space_ids_by_name.get(str(peer.get("space", "default")).strip())

                existing_peer = (
                    peer_repo.get_by_space_and_name(space_id, peer_name)
                    if space_id is not None
                    else peer_repo.find_one("LOWER(name) = LOWER(?)", (peer_name,))
                )
                if existing_peer:
                    peer_id = existing_peer["id"]
                else:
                    peer_id = gen_random_string(12)
                    keypair = PKITool.generate_wireguard_keypair()
                    peer_repo.persist(
                        {
                            "id": peer_id,
                            "user_id": None,
                            "space_id": space_id,
                            "name": peer_name,
                            "local_ip": local_ip,
                            "public_key": peer.get("public_key") or keypair["public_key"],
                            "private_key": peer.get("private_key") or keypair["private_key"],
                            "preshared_key": peer.get("preshared_key") or PKITool.generate_preshared_key(),
                            "transport_mode": peer.get("transport_mode") or "direct",
                            "is_active": peer.get("is_active", True),
                        }
                    )

                peer_record = {"id": peer_id, "local_ip": local_ip, "space_id": space_id}
                peer_by_name[peer_name] = peer_record

                if not session_repo.get_all_by_peer_id(peer_id):
                    session_repo.persist(
                        {
                            "peer_id": peer_id,
                            "local_ip": local_ip,
                            "state": "provisioned",
                        }
                    )
                    logger.info(
                        f"Seeded peer '{peer_name}' ({local_ip})"
                    )

        nft_rules = []
        seeded_rules = []
        for space in seed_data.get("spaces", []):
            space_name = str(space.get("name", "")).strip()
            for rule in space.get("rules", []):
                seeded_rules.append({**rule, "space": space_name})
        for rule in seed_data.get("rules", []):
            seeded_rules.append(rule)

        with RuleRepository() as rule_repo, SpaceRepository() as space_repo:
            for rule in seeded_rules:
                rule_type = str(rule.get("rule_type") or "routing").strip().lower()
                space_name = str(rule.get("space", "default")).strip()

                if rule_type == "host":
                    target_host = str(rule.get("target_host") or "").strip()
                    if not target_host:
                        continue
                    src_peer = (
                        peer_by_name.get(str(rule.get("src_peer", "")).strip())
                        if rule.get("src_peer")
                        else None
                    )
                    space_id = space_ids_by_name.get(space_name) or (
                        src_peer.get("space_id") if src_peer else None
                    )
                    if not space_id:
                        continue
                    space_obj = space_repo.get_by_id(space_id)
                    listen_port = int(rule.get("listen_port") or rule["port"])
                    rule_repo.persist(
                        {
                            "space_id": space_id,
                            "rule_type": "host",
                            "src_peer_id": src_peer["id"] if src_peer else None,
                            "dst_peer_id": None,
                            "target_host": target_host,
                            "proto": rule.get("proto", "tcp"),
                            "listen_port": listen_port,
                            "port": int(rule["port"]),
                            "is_active": rule.get("is_active", True),
                            "created_by": space_obj.get("owner_id") if space_obj else None,
                        }
                    )
                    if rule.get("is_active", True) is False:
                        continue
                    nft_rules.append(
                        {
                            "rule_type": "host",
                            "space_id": space_id,
                            "space_name": space_obj.get("name") if space_obj else space_name,
                            "space_cidr": space_obj.get("subnet") if space_obj else None,
                            "src_ip": src_peer["local_ip"] if src_peer else None,
                            "target_host": target_host,
                            "proto": rule.get("proto", "tcp"),
                            "listen_port": listen_port,
                            "port": int(rule["port"]),
                        }
                    )
                    continue

                dst_peer = peer_by_name.get(str(rule.get("dst_peer", "")).strip())
                if not dst_peer:
                    continue

                src_peer = None
                if rule_type == "routing":
                    src_peer = peer_by_name.get(str(rule.get("src_peer", "")).strip())
                    if not src_peer:
                        continue

                space_id = space_ids_by_name.get(space_name) or dst_peer.get("space_id")
                if str(dst_peer.get("space_id")) != str(space_id) or (
                    src_peer and str(src_peer.get("space_id")) != str(space_id)
                ):
                    logger.warning(f"Skipping rule across different spaces: {rule}")
                    continue

                space_obj = space_repo.get_by_id(space_id) if space_id else None
                listen_port = (
                    int(rule["listen_port"])
                    if rule_type == "service" and rule.get("listen_port")
                    else (int(rule["port"]) if rule_type == "service" else None)
                )
                rule_repo.persist(
                    {
                        "space_id": space_id,
                        "rule_type": rule_type,
                        "src_peer_id": src_peer["id"] if src_peer else None,
                        "dst_peer_id": dst_peer["id"],
                        "proto": rule.get("proto", "tcp"),
                        "listen_port": listen_port,
                        "port": int(rule["port"]),
                        "is_active": rule.get("is_active", True),
                        "created_by": space_obj.get("owner_id") if space_obj else None,
                    }
                )
                if rule.get("is_active", True) is False:
                    continue
                nft_rules.append(
                    {
                        "rule_type": rule_type,
                        "space_id": space_id,
                        "space_name": space_obj.get("name") if space_obj else space_name,
                        "space_cidr": space_obj.get("subnet") if space_obj else None,
                        "src_ip": src_peer["local_ip"] if src_peer else None,
                        "dst_ip": dst_peer["local_ip"],
                        "proto": rule.get("proto", "tcp"),
                        "listen_port": listen_port,
                        "port": int(rule["port"]),
                    }
                )

        cls.apply_nftables_rules(nft_rules)

    @classmethod
    def get_dashboard_summary(cls, interface: str = "wg0") -> Dict[str, Any]:
        """Return live dashboard summary: connected peers, spaces, pending changes, and services."""
        live_state = cls.read_wg_dump(interface=interface)
        with (
            SpaceRepository() as space_repo,
            PeerRepository() as peer_repo,
            ChangeRepository() as change_repo,
        ):
            spaces_raw = space_repo.get_all().get("data", [])
            peers_raw = peer_repo.get_all().get("data", [])
            pending_changes = change_repo.list_changes()

        spaces_by_id = {s.get("id"): s.get("name") or "default" for s in spaces_raw}
        peer_items: List[Dict[str, Any]] = []
        online_count = 0

        for peer in peers_raw:
            pub_key = peer.get("public_key") or ""
            rt = live_state.get(pub_key, {})
            connected = bool(rt.get("connected", False))
            if connected:
                online_count += 1
            last_conn = rt.get("last_connected_at")
            peer_items.append(
                {
                    "id": peer.get("id"),
                    "name": peer.get("name"),
                    "space_id": peer.get("space_id"),
                    "space_name": spaces_by_id.get(peer.get("space_id"), "default"),
                    "local_ip": peer.get("local_ip"),
                    "transport_mode": peer.get("transport_mode") or "direct",
                    "is_active": peer.get("is_active", True),
                    "connected": connected,
                    "remote_ip": rt.get("remote_ip"),
                    "remote_port": rt.get("remote_port"),
                    "bytes_received": int(rt.get("bytes_received") or 0),
                    "bytes_sent": int(rt.get("bytes_sent") or 0),
                    "last_connected_at": last_conn.isoformat()
                    if hasattr(last_conn, "isoformat")
                    else last_conn,
                }
            )

        peer_items.sort(
            key=lambda item: (not item["connected"], str(item.get("name") or "").lower())
        )

        total_peers = len(peer_items)
        return {
            "peers": {
                "total": total_peers,
                "online": online_count,
                "offline": total_peers - online_count,
                "items": peer_items,
            },
            "spaces": {
                "total": len(spaces_raw),
                "active": len(spaces_raw),
                "inactive": 0,
            },
            "pending_changes": {
                "count": len(pending_changes),
                "items": pending_changes,
            },
            "services": cls.get_services_status(interface=interface),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @classmethod
    def get_services_status(cls, interface: str = "wg0") -> Dict[str, Any]:
        """Return live runtime status for wireguard, wstunnel, and userspace services."""
        with ConfigRepository() as cfg_repo:
            active_cfg = cfg_repo.get_active() or {}

        listen_port = int(active_cfg.get("listen_port") or 51820)
        wstunnel_enabled = bool(active_cfg.get("wstunnel_enabled", False))
        wstunnel_port = int(active_cfg.get("wstunnel_port") or 8080)

        us_enabled = config.WG_MODE == "virtual"
        us_info = VirtualWgTool.get_status()
        us_running = bool(us_info.get("running"))
        us_status = (
            "running"
            if us_running
            else ("stopped" if us_enabled else "inactive")
        )

        wg_native_enabled = config.WG_MODE == "native"
        if wg_native_enabled:
            wg_running = False
            if shutil.which("wg"):
                res = run_ctl_action(
                    "wg_show",
                    {"interface": interface},
                    fallback_cmd=["wg", "show", interface],
                )
                wg_running = res.returncode == 0
            wg_status = "running" if wg_running else "stopped"
        else:
            wg_running = us_running
            wg_status = "running" if wg_running else "stopped"

        wst_info = WstunnelTool.get_status()
        wst_running = bool(wst_info.get("running"))
        wst_status = (
            "running"
            if wst_running
            else ("stopped" if wstunnel_enabled else "disabled")
        )

        return {
            "wg_mode": config.WG_MODE,
            "services": {
                "wireguard": {
                    "status": wg_status,
                    "running": wg_running,
                    "enabled": True,
                    "port": listen_port,
                    "interface": interface if wg_native_enabled else "userspace",
                },
                "wstunnel": {
                    "status": wst_status,
                    "running": wst_running,
                    "enabled": wstunnel_enabled,
                    "port": wstunnel_port,
                    "pid": wst_info.get("pid"),
                },
                "userspace": {
                    "status": us_status,
                    "running": us_running,
                    "enabled": us_enabled,
                    "port": listen_port,
                    "pid": us_info.get("pid"),
                },
            },
        }

    @staticmethod
    def read_wg_dump(
        interface: str = "wg0", handshake_ttl_seconds: int = 180
    ) -> Dict[str, Dict[str, Any]]:
        """Read live peer handshake and transfer state via `wg show <interface> dump`."""
        if config.WG_MODE == "virtual":
            return VirtualWgTool.read_dump(handshake_ttl_seconds=handshake_ttl_seconds)

        wg_bin = shutil.which("wg")
        if not wg_bin:
            return {}

        res = run_ctl_action(
            "wg_show_dump",
            {"interface": interface},
            fallback_cmd=[wg_bin, "show", interface, "dump"],
        )
        if res.returncode != 0 or not res.stdout.strip():
            return {}

        lines = res.stdout.strip().splitlines()
        if len(lines) <= 1:
            return {}

        now_ts = int(datetime.now(timezone.utc).timestamp())
        peers_state: Dict[str, Dict[str, Any]] = {}

        for line in lines[1:]:
            cols = line.split("\t")
            if len(cols) < 7:
                continue
            pub_key = cols[0].strip()
            endpoint = cols[2].strip()
            latest_handshake = int(cols[4]) if cols[4].isdigit() else 0
            rx_bytes = int(cols[5]) if cols[5].isdigit() else 0
            tx_bytes = int(cols[6]) if cols[6].isdigit() else 0

            remote_ip = None
            remote_port = None
            if endpoint and endpoint != "(none)" and ":" in endpoint:
                host_part, port_part = endpoint.rsplit(":", 1)
                remote_ip = host_part.strip("[]")
                if port_part.isdigit():
                    remote_port = int(port_part)

            connected = (
                latest_handshake > 0
                and (now_ts - latest_handshake) <= handshake_ttl_seconds
            )
            last_connected_at = (
                datetime.fromtimestamp(latest_handshake, tz=timezone.utc)
                if latest_handshake > 0
                else None
            )

            peers_state[pub_key] = {
                "connected": connected,
                "remote_ip": remote_ip,
                "remote_port": remote_port,
                "bytes_received": rx_bytes,
                "bytes_sent": tx_bytes,
                "last_connected_at": last_connected_at,
            }

        return peers_state

    @classmethod
    def apply_server_config(cls, interface: str = "wg0") -> Dict[str, Any]:
        """Render WireGuard & nftables configs from DuckDB, apply them, and return detailed logs."""
        logs: List[str] = []
        server_keys = PKITool.ensure_server_wireguard_keypair()
        with ConfigRepository() as cfg_repo:
            active_cfg = cfg_repo.get_active() or {}

        listen_port = int(active_cfg.get("listen_port") or 51820)
        public_port = int(active_cfg.get("public_port") or listen_port)
        server_address = active_cfg.get("server_address") or "10.100.0.1/16"
        raw_endpoint = active_cfg.get("endpoint") or os.environ.get("WG_ENDPOINT") or "localhost"
        endpoint = raw_endpoint if ":" in raw_endpoint else f"{raw_endpoint}:{public_port}"

        if config.WG_MODE == "virtual":
            logs.append(f"[virtual-wg] Operating in userspace mode (WG_MODE=virtual, listen_port={listen_port})")
            virtual_res = VirtualWgTool.sync_from_db(
                server_private_key=server_keys["private_key"],
                listen_port=listen_port,
                mtu=int(active_cfg.get("mtu") or 1280),
            )
            logs.extend(virtual_res.get("logs", []))
            logs.extend(
                WstunnelTool.sync_server(
                    enabled=bool(active_cfg.get("wstunnel_enabled", False)),
                    listen_port=int(active_cfg.get("wstunnel_port") or 8080),
                    wg_listen_port=listen_port,
                    path_prefix=active_cfg.get("wstunnel_path_prefix"),
                )
            )
            return {"success": bool(virtual_res.get("success", True)), "logs": logs}

        logs.append(f"[render] Generating WireGuard ({interface}) & nftables configs (endpoint={endpoint})")
        rendered = render_from_db(
            wg_dir="/etc/wireguard",
            nftables_conf_path="/etc/nftables.conf",
            ports_conf_path="/etc/nftables.d/linkon_ports.nft",
            server_private_key=server_keys["private_key"],
            server_public_key=server_keys["public_key"],
            endpoint=endpoint,
            listen_port=listen_port,
            server_address=server_address,
        )
        logs.append(f"[render] wg0={rendered['wg0']}, clients={len(rendered['clients'])}")
        logs.append(f"[render] nftables={rendered['nftables']}, ports={rendered['nftables_ports']}")

        wg_quick_bin = shutil.which("wg-quick")
        wg_bin = shutil.which("wg")
        if not wg_quick_bin or not wg_bin:
            msg = "[wireguard] wg/wg-quick binary not found; skipping interface reload"
            logger.warning(msg)
            logs.append(msg)
            return {"success": False, "logs": logs, "rendered": rendered}

        check_iface = run_ctl_action(
            "wg_show",
            {"interface": interface},
            fallback_cmd=[wg_bin, "show", interface],
        )
        if check_iface.returncode != 0:
            up_res = run_ctl_action(
                "wg_quick_up",
                {"interface": interface},
                fallback_cmd=[wg_quick_bin, "up", interface],
            )
            if up_res.stdout.strip():
                logs.append(up_res.stdout.strip())
            if up_res.stderr.strip():
                logs.append(up_res.stderr.strip())
            if up_res.returncode != 0:
                detail = (up_res.stderr or up_res.stdout or "").strip()
                err_msg = f"[wireguard] Failed to start {interface} (exit={up_res.returncode})"
                if detail:
                    logger.error(f"{err_msg}: {detail}")
                else:
                    logger.error(err_msg)
                logs.append(err_msg)
                return {"success": False, "logs": logs, "rendered": rendered}
            ok_msg = f"[wireguard] Interface {interface} started"
            logger.info(ok_msg)
            logs.append(ok_msg)
            logs.extend(
                WstunnelTool.sync_server(
                    enabled=bool(active_cfg.get("wstunnel_enabled", False)),
                    listen_port=int(active_cfg.get("wstunnel_port") or 8080),
                    wg_listen_port=listen_port,
                    path_prefix=active_cfg.get("wstunnel_path_prefix"),
                )
            )
            return {"success": True, "logs": logs, "rendered": rendered}

        strip_res = run_ctl_action(
            "wg_quick_strip",
            {"interface": interface},
            fallback_cmd=[wg_quick_bin, "strip", interface],
        )
        if strip_res.returncode != 0:
            err_msg = f"[wireguard] wg-quick strip failed: {strip_res.stderr.strip()}"
            logger.error(err_msg)
            logs.append(err_msg)
            return {"success": False, "logs": logs, "rendered": rendered}

        sync_res = run_ctl_action(
            "wg_syncconf",
            {"interface": interface},
            fallback_cmd=[wg_bin, "syncconf", interface, "/dev/stdin"],
            stdin_data=strip_res.stdout,
        )
        if sync_res.returncode != 0:
            err_msg = f"[wireguard] wg syncconf failed: {sync_res.stderr.strip()}"
            logger.error(err_msg)
            logs.append(err_msg)
            return {"success": False, "logs": logs, "rendered": rendered}
        logs.append(f"[wireguard] Synchronized {interface} via wg syncconf")

        ip_bin = shutil.which("ip")
        server_addrs = rendered.get("server_addresses") or []
        if ip_bin and server_addrs:
            for addr in server_addrs:
                run_ctl_action(
                    "ip_addr_replace",
                    {"interface": interface, "addr": addr},
                    fallback_cmd=[ip_bin, "addr", "replace", addr, "dev", interface],
                )
            logs.append(
                f"[wireguard] Synced {interface} addresses: {', '.join(server_addrs)}"
            )

        if shutil.which("nft"):
            nft_check = run_ctl_action(
                "nft_check",
                {"path": "/etc/nftables.conf"},
                fallback_cmd=["nft", "-c", "-f", "/etc/nftables.conf"],
            )
            if nft_check.returncode != 0:
                err_msg = f"[nftables] Syntax check failed: {nft_check.stderr.strip()}"
                logger.error(err_msg)
                logs.append(err_msg)
                return {"success": False, "logs": logs, "rendered": rendered}

            nft_apply = run_ctl_action(
                "nft_apply",
                {"path": "/etc/nftables.conf"},
                fallback_cmd=["nft", "-f", "/etc/nftables.conf"],
            )
            if nft_apply.returncode != 0:
                err_msg = f"[nftables] Apply failed: {nft_apply.stderr.strip()}"
                logger.error(err_msg)
                logs.append(err_msg)
                return {"success": False, "logs": logs, "rendered": rendered}
            logs.append("[nftables] Applied /etc/nftables.conf and /etc/nftables.d/linkon_ports.nft")

        logs.extend(
            WstunnelTool.sync_server(
                enabled=bool(active_cfg.get("wstunnel_enabled", False)),
                listen_port=int(active_cfg.get("wstunnel_port") or 8080),
                wg_listen_port=listen_port,
                path_prefix=active_cfg.get("wstunnel_path_prefix"),
            )
        )
        logger.info(f"Synchronized WireGuard interface {interface} without downtime")
        return {"success": True, "logs": logs, "rendered": rendered}

    @classmethod
    def export_to_config(cls, scope: str = "full") -> Dict[str, Any]:
        """Export global config (basic) or full database backup (full) as config.json."""
        normalized_scope = (scope or "full").strip().lower()
        if normalized_scope not in ("basic", "full"):
            raise ValueError("Invalid export scope. Must be 'basic' or 'full'.")

        with ConfigRepository() as cfg_repo:
            active_cfg = cfg_repo.get_active() or {}

        config_section: Dict[str, Any] = {
            "endpoint": active_cfg.get("endpoint") or os.environ.get("WG_ENDPOINT") or "localhost",
            "public_port": int(active_cfg.get("public_port") or 51820),
            "listen_port": int(active_cfg.get("listen_port") or 51820),
            "server_address": active_cfg.get("server_address") or "10.100.0.1/16",
            "dns": active_cfg.get("dns"),
            "persistent_keepalive": int(active_cfg.get("persistent_keepalive") or 25),
            "mtu": active_cfg.get("mtu") if active_cfg.get("mtu") is not None else 1420,
            "wstunnel_enabled": bool(active_cfg.get("wstunnel_enabled", False)),
            "wstunnel_port": int(active_cfg.get("wstunnel_port") or 8080),
            "wstunnel_url": active_cfg.get("wstunnel_url"),
            "wstunnel_path_prefix": active_cfg.get("wstunnel_path_prefix"),
        }

        if normalized_scope == "basic":
            return {
                "scope": "basic",
                "config": config_section,
            }

        server_keys = PKITool.ensure_server_wireguard_keypair()
        config_section["server_keys"] = {
            "private_key": server_keys["private_key"],
            "public_key": server_keys["public_key"],
        }

        with (
            UserRepository() as user_repo,
            SpaceRepository() as space_repo,
            SpaceMembershipRepository() as spm_repo,
            PeerRepository() as peer_repo,
            RuleRepository() as rule_repo,
        ):
            users_raw = user_repo.get_all()["data"]
            spaces_raw = space_repo.get_all()["data"]
            memberships_raw = spm_repo.get_all()["data"]
            peers_raw = peer_repo.get_all()["data"]
            rules_raw = rule_repo.get_all()["data"]

        users_by_id = {str(u["id"]): u for u in users_raw}
        peers_by_id = {str(p["id"]): p for p in peers_raw}

        users_export = [
            {
                "username": u.get("username"),
                "email": u.get("email"),
                "password_hash": u.get("password_hash"),
                "first_name": u.get("first_name"),
                "last_name": u.get("last_name"),
                "role": u.get("role"),
                "authorities": u.get("authorities") or [],
                "is_active": u.get("is_active", True),
            }
            for u in users_raw
        ]

        spaces_export = []
        for s in spaces_raw:
            sid = str(s["id"])
            owner_user = users_by_id.get(str(s.get("owner_id")))
            member_usernames = []
            for m in memberships_raw:
                if str(m.get("space_id")) != sid:
                    continue
                m_user = users_by_id.get(str(m.get("user_id")))
                if m_user and m_user.get("username") != (owner_user.get("username") if owner_user else None):
                    if m_user["username"] not in member_usernames:
                        member_usernames.append(m_user["username"])

            space_peers = []
            for p in peers_raw:
                if str(p.get("space_id")) != sid:
                    continue
                peer_entry: Dict[str, Any] = {
                    "name": p.get("name"),
                    "local_ip": p.get("local_ip"),
                    "public_key": p.get("public_key"),
                    "private_key": p.get("private_key"),
                    "transport_mode": p.get("transport_mode") or "direct",
                    "is_active": p.get("is_active", True),
                }
                if p.get("preshared_key"):
                    peer_entry["preshared_key"] = p.get("preshared_key")
                space_peers.append(peer_entry)

            space_rules = []
            for r in rules_raw:
                if str(r.get("space_id")) != sid:
                    continue
                r_type = r.get("rule_type") or "routing"
                if r_type == "host":
                    target_host = r.get("target_host")
                    if not target_host:
                        continue
                    src_p = peers_by_id.get(str(r.get("src_peer_id"))) if r.get("src_peer_id") else None
                    host_rule_entry: Dict[str, Any] = {
                        "rule_type": "host",
                        "target_host": target_host,
                        "proto": r.get("proto", "tcp"),
                        "listen_port": int(r.get("listen_port") or r["port"]),
                        "port": int(r["port"]),
                        "is_active": r.get("is_active", True),
                    }
                    if src_p:
                        host_rule_entry["src_peer"] = src_p.get("name")
                    space_rules.append(host_rule_entry)
                    continue
                dst_p = peers_by_id.get(str(r.get("dst_peer_id")))
                if not dst_p:
                    continue
                if r_type == "service":
                    space_rules.append(
                        {
                            "rule_type": "service",
                            "dst_peer": dst_p.get("name"),
                            "proto": r.get("proto", "tcp"),
                            "listen_port": int(r.get("listen_port") or r["port"]),
                            "port": int(r["port"]),
                            "is_active": r.get("is_active", True),
                        }
                    )
                else:
                    src_p = peers_by_id.get(str(r.get("src_peer_id")))
                    if not src_p:
                        continue
                    space_rules.append(
                        {
                            "rule_type": "routing",
                            "src_peer": src_p.get("name"),
                            "dst_peer": dst_p.get("name"),
                            "proto": r.get("proto", "tcp"),
                            "port": int(r["port"]),
                            "is_active": r.get("is_active", True),
                        }
                    )

            spaces_export.append(
                {
                    "name": s.get("name"),
                    "description": s.get("description"),
                    "subnet": s.get("subnet"),
                    "owner": owner_user.get("username") if owner_user else None,
                    "members": member_usernames,
                    "peers": space_peers,
                    "rules": space_rules,
                }
            )

        return {
            "scope": "full",
            "config": config_section,
            "users": users_export,
            "spaces": spaces_export,
        }

    @classmethod
    def import_from_config(cls, seed_data: Dict[str, Any]) -> str:
        """Import basic global config or clear and re-seed all tables from a full config.json."""
        if not isinstance(seed_data, dict):
            raise ValueError("Invalid config.json payload")

        explicit_scope = str(seed_data.get("scope") or "").strip().lower()
        has_entities = any(
            key in seed_data for key in ("users", "spaces", "peers", "rules")
        )
        resolved_scope = (
            "basic"
            if explicit_scope == "basic" or (not explicit_scope and not has_entities)
            else "full"
        )

        if resolved_scope == "basic":
            seed_cfg = seed_data.get("config")
            if not isinstance(seed_cfg, dict):
                raise ValueError("Missing 'config' object in basic config.json payload")

            server_keys = seed_cfg.get("server_keys")
            if (
                isinstance(server_keys, dict)
                and server_keys.get("private_key")
                and server_keys.get("public_key")
            ):
                PKITool.set_server_wireguard_keypair(
                    server_keys["private_key"], server_keys["public_key"]
                )

            cfg_payload = ConfigSchema().load(seed_cfg)
            with ConfigRepository() as cfg_repo:
                cfg_repo.save_active(cfg_payload)

            PKITool.ensure_server_wireguard_keypair()
            cls.start_server()
            logger.info("Imported basic global configuration without altering existing entities")
            return "basic"

        for repo_cls in (
            SessionRepository,
            RuleRepository,
            PeerRepository,
            SpaceMembershipRepository,
            SpaceRepository,
            UserRepository,
            ConfigRepository,
        ):
            with repo_cls() as repo:
                repo.delete("1=1")

        cls.seed_from_data(seed_data, source="import")
        PKITool.ensure_server_wireguard_keypair()
        cls.start_server()
        return "full"

    @classmethod
    def start_server(cls, interface: str = "wg0") -> bool:
        """Render WireGuard & nftables configs from DuckDB and bring up or sync wg0."""
        result = cls.apply_server_config(interface=interface)
        return bool(result.get("success"))

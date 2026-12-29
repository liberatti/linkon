"""Controller for WireGuard peer management endpoints."""

import ipaddress
import os
from urllib.parse import urlparse, urlunparse

from flask import Blueprint, Response, g, request
from marshmallow import ValidationError

from api.model.peer_model import PeerCreateSchema, PeerUpdateSchema
from api.repository.config_repository import ChangeRepository, ConfigRepository
from api.repository.peer_repository import PeerRepository
from api.repository.rule_repository import RuleRepository
from api.repository.session_repository import SessionRepository
from api.repository.space_repository import SpaceMembershipRepository, SpaceRepository
from api.tools.pki_tool import PKITool
from api.tools.wireguard_tool import WireGuardTool
from api.tools.wstunnel_tool import WstunnelTool
from engine.render import OVERLAY_SUPERNET, _get_jinja_env
from middleware.base_controller import (
    get_pagination,
    has_any_authority,
    response_data,
    response_data_removed,
    response_error,
    response_error_404,
    response_error_parse,
)
from middleware.common_utils import gen_random_string

routes = Blueprint("peer", __name__)


@routes.after_request
def track_peer_changes(response: Response) -> Response:
    """Record pending peer changes after successful mutating requests."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status_code in (200, 201):
        with ChangeRepository() as change_dao:
            change_dao.record_change("peer")
    return response


def _is_admin_or_superuser() -> bool:
    payload = getattr(g, "user_payload", None) or {}
    authorities = set(payload.get("authorities") or [])
    if payload.get("role"):
        authorities.add(payload["role"])
    return bool({"admin", "superuser"} & authorities)


def _can_access_space(space_id: int, user_id: str | None) -> bool:
    if _is_admin_or_superuser():
        return True
    if not user_id:
        return False
    with SpaceRepository() as space_repo, SpaceMembershipRepository() as spm_repo:
        space = space_repo.get_by_id(space_id)
        if space and str(space.get("owner_id")) == str(user_id):
            return True
        membership = spm_repo.find_one(
            "space_id = ? AND user_id = ?", (space_id, str(user_id))
        )
        return membership is not None


def _can_access_peer(peer: dict, user_id: str | None) -> bool:
    if _is_admin_or_superuser():
        return True
    if peer.get("space_id") is not None:
        return _can_access_space(int(peer["space_id"]), user_id)
    return bool(user_id and str(peer.get("user_id")) == str(user_id))


def _sanitize_peer(
    peer: dict,
    session_status: dict[str, dict] | None = None,
    live_wg: dict[str, dict] | None = None,
) -> dict:
    data = dict(peer)
    data.pop("private_key", None)
    if session_status is not None:
        info = session_status.get(str(data.get("id")), {})
        data["connected"] = bool(info.get("connected", False))
        data["remote_ip"] = info.get("remote_ip")
        data["remote_port"] = info.get("remote_port")
        data["last_connected_at"] = info.get("last_connected_at")
    if live_wg is not None and data.get("public_key") in live_wg:
        wg_info = live_wg[data["public_key"]]
        data["connected"] = bool(wg_info.get("connected", False))
        if wg_info.get("remote_ip") is not None:
            data["remote_ip"] = wg_info["remote_ip"]
        if wg_info.get("remote_port") is not None:
            data["remote_port"] = wg_info["remote_port"]
        if wg_info.get("last_connected_at") is not None:
            data["last_connected_at"] = wg_info["last_connected_at"].isoformat()
    return data


def _get_peer_session_status() -> dict[str, dict]:
    """Return connection state and latest session timestamp keyed by peer_id."""
    with SessionRepository() as session_repo:
        sessions = session_repo.find_all(order_by="created_at DESC")
    status_by_peer: dict[str, dict] = {}
    for s in sessions:
        pid = s.get("peer_id")
        if not pid:
            continue
        pid_str = str(pid)
        entry = status_by_peer.setdefault(
            pid_str,
            {
                "connected": False,
                "remote_ip": None,
                "remote_port": None,
                "last_connected_at": None,
            },
        )
        if s.get("state") == "activated":
            entry["connected"] = True
        if entry["remote_ip"] is None and s.get("remote_ip"):
            entry["remote_ip"] = s["remote_ip"]
            entry["remote_port"] = s.get("remote_port")
        if entry["last_connected_at"] is None and s.get("created_at") is not None:
            created = s["created_at"]
            entry["last_connected_at"] = (
                created.isoformat() if hasattr(created, "isoformat") else str(created)
            )
    return status_by_peer


@routes.route("", methods=["GET"])
@has_any_authority()
def search() -> Response:
    """List WireGuard peers filtered by space_id or user_id."""
    space_id = request.args.get("space_id", type=int)
    current_user_id = getattr(g, "upk", None)
    session_status = _get_peer_session_status()
    live_wg = WireGuardTool.read_wg_dump()

    with PeerRepository() as dao:
        if space_id is not None:
            if not _can_access_space(space_id, current_user_id):
                return response_error("Forbidden", code=403)
            peers = dao.get_all_by_space_id(space_id)
            return response_data({"metadata": {"page": 1, "per_page": len(peers), "total_elements": len(peers)}, "data": [_sanitize_peer(p, session_status, live_wg) for p in peers]}, schema=dao.pageSchema)

        if _is_admin_or_superuser():
            result = dao.get_all(pagination=get_pagination())
            result["data"] = [_sanitize_peer(p, session_status, live_wg) for p in result.get("data", [])]
            return response_data(result, schema=dao.pageSchema)

        all_peers = dao.get_all()["data"]
        peers = [p for p in all_peers if _can_access_peer(p, current_user_id)]
        return response_data({"metadata": {"page": 1, "per_page": len(peers), "total_elements": len(peers)}, "data": [_sanitize_peer(p, session_status, live_wg) for p in peers]}, schema=dao.pageSchema)


@routes.route("/<peer_id>", methods=["GET"])
@has_any_authority()
def get(peer_id: str) -> Response:
    """Retrieve a specific peer by ID."""
    current_user_id = getattr(g, "upk", None)
    session_status = _get_peer_session_status()
    live_wg = WireGuardTool.read_wg_dump()
    with PeerRepository() as dao:
        peer = dao.get_by_id(peer_id)
        if not peer:
            return response_error_404()
        if not _can_access_peer(peer, current_user_id):
            return response_error("Forbidden", code=403)
        return response_data(_sanitize_peer(peer, session_status, live_wg), schema=dao.schema)


def _allocate_next_free_ip(space: dict, peer_repo: PeerRepository) -> str:
    """Find the next available overlay IP in the Space subnet not used by any peer."""
    subnet_str = space.get("subnet") or f"10.100.{space['id']}.0/24"
    space_net = ipaddress.IPv4Network(subnet_str, strict=False)
    gateway_ip = space_net.network_address + 1 if space_net.num_addresses >= 4 else None
    used_ips = {
        str(p.get("local_ip")).strip()
        for p in peer_repo.get_all()["data"]
        if p.get("local_ip")
    }
    for host_ip in space_net.hosts():
        if gateway_ip is not None and host_ip == gateway_ip:
            continue
        ip_str = str(host_ip)
        if ip_str not in used_ips:
            return ip_str
    raise ValueError(f"No free IP addresses available in Space subnet {space_net}")


@routes.route("/next-ip", methods=["GET"])
@has_any_authority()
def get_next_ip() -> Response:
    """Return the next free overlay IP for a Space."""
    space_id = request.args.get("space_id", type=int)
    if space_id is None:
        return response_error("space_id query parameter is required", code=400)
    with SpaceRepository() as space_repo:
        space = space_repo.get_by_id(space_id)
        if not space:
            return response_error_404()
    try:
        with PeerRepository() as dao:
            next_ip = _allocate_next_free_ip(space, dao)
        return response_data({"local_ip": next_ip})
    except ValueError as err:
        return response_error(msg=str(err), code=400)


@routes.route("", methods=["POST"])
@has_any_authority()
def save() -> Response:
    """Create a new WireGuard peer with generated WireGuard keys and SSL certificate."""
    try:
        dto = PeerCreateSchema().load(request.json or {})

        with SpaceRepository() as space_repo:
            space = space_repo.get_by_id(dto["space_id"])
            if not space:
                return response_error("Space not found", code=404)

        with PeerRepository() as dao:
            if dto.get("local_ip") and dto["local_ip"].strip():
                ip_obj = ipaddress.IPv4Address(dto["local_ip"].strip())
                if ip_obj not in OVERLAY_SUPERNET:
                    return response_error(f"IP must belong to {OVERLAY_SUPERNET}", code=400)
                if space.get("subnet"):
                    space_net = ipaddress.IPv4Network(space["subnet"], strict=False)
                    if ip_obj not in space_net:
                        return response_error(f"IP must belong to Space subnet {space_net}", code=400)
                    if space_net.num_addresses >= 4 and ip_obj == space_net.network_address + 1:
                        return response_error("IP is reserved for the Space gateway", code=400)
                if dao.get_by_local_ip(str(ip_obj)):
                    return response_error("Overlay IP is already assigned", code=409)
            else:
                ip_obj = ipaddress.IPv4Address(_allocate_next_free_ip(space, dao))

            if dao.get_by_space_and_name(dto["space_id"], dto["name"].strip()):
                return response_error("Peer name already exists in this Space", code=409)

            peer_id = gen_random_string(12)
            keypair = PKITool.generate_wireguard_keypair()
            preshared_key = PKITool.generate_preshared_key()

            dao.persist(
                {
                    "id": peer_id,
                    "user_id": None,
                    "space_id": dto["space_id"],
                    "name": dto["name"].strip(),
                    "local_ip": str(ip_obj),
                    "public_key": dto.get("public_key") or keypair["public_key"],
                    "private_key": keypair["private_key"],
                    "preshared_key": preshared_key,
                    "transport_mode": dto.get("transport_mode", "direct"),
                    "is_active": dto.get("is_active", True),
                }
            )
            created = dao.get_by_id(peer_id)
            return response_data(_sanitize_peer(created), schema=dao.schema, status_code=201)
    except ValidationError as err:
        return response_error_parse(err)
    except ValueError as err:
        return response_error(msg=str(err), code=400)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<peer_id>", methods=["PUT"])
@has_any_authority()
def update(peer_id: str) -> Response:
    """Update an existing WireGuard peer."""
    try:
        dto = PeerUpdateSchema().load(request.json or {})
        current_user_id = getattr(g, "upk", None)

        with PeerRepository() as dao:
            existing = dao.get_by_id(peer_id)
            if not existing:
                return response_error_404()
            if not _can_access_peer(existing, current_user_id):
                return response_error("Forbidden", code=403)

            update_data = {}
            if "name" in dto:
                update_data["name"] = dto["name"].strip()
            if "local_ip" in dto:
                ip_obj = ipaddress.IPv4Address(dto["local_ip"].strip())
                if ip_obj not in OVERLAY_SUPERNET:
                    return response_error(f"IP must belong to {OVERLAY_SUPERNET}", code=400)
                if existing.get("space_id") is not None:
                    with SpaceRepository() as space_repo:
                        space = space_repo.get_by_id(existing["space_id"])
                    if space and space.get("subnet"):
                        space_net = ipaddress.IPv4Network(space["subnet"], strict=False)
                        if space_net.num_addresses >= 4 and ip_obj == space_net.network_address + 1:
                            return response_error("IP is reserved for the Space gateway", code=400)
                other = dao.get_by_local_ip(str(ip_obj))
                if other and str(other.get("id")) != str(peer_id):
                    return response_error("Overlay IP is already assigned", code=409)
                update_data["local_ip"] = str(ip_obj)
            if "transport_mode" in dto:
                update_data["transport_mode"] = dto["transport_mode"]
            if "is_active" in dto:
                update_data["is_active"] = dto["is_active"]

            dao.update_by_id(peer_id, update_data)
            updated = dao.get_by_id(peer_id)
            return response_data(_sanitize_peer(updated), schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except ValueError as err:
        return response_error(msg=str(err), code=400)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<peer_id>", methods=["DELETE"])
@has_any_authority()
def delete(peer_id: str) -> Response:
    """Delete a WireGuard peer along with its sessions and access rules."""
    current_user_id = getattr(g, "upk", None)
    with (
        PeerRepository() as dao,
        RuleRepository() as rule_repo,
        SessionRepository() as session_repo,
    ):
        existing = dao.get_by_id(peer_id)
        if not existing:
            return response_error_404()
        if not _can_access_peer(existing, current_user_id):
            return response_error("Forbidden", code=403)
        rule_repo.delete_by_peer_id(peer_id)
        session_repo.delete_by_peer_id(peer_id)
        dao.delete_by_id(peer_id)
        return response_data_removed(peer_id)


@routes.route("/<peer_id>/config", methods=["GET"])
@has_any_authority()
def download_config(peer_id: str) -> Response:
    """Render and download the WireGuard client configuration (.conf) for a peer."""
    current_user_id = getattr(g, "upk", None)
    with PeerRepository() as dao:
        peer = dao.get_by_id(peer_id)
        if not peer:
            return response_error_404()
        if not _can_access_peer(peer, current_user_id):
            return response_error("Forbidden", code=403)

    space_name = "default"
    space_cidr = str(ipaddress.IPv4Network(f"{peer['local_ip']}/24", strict=False))
    if peer.get("space_id") is not None:
        with SpaceRepository() as space_repo:
            space = space_repo.get_by_id(peer["space_id"])
            if space:
                space_name = space.get("name") or space_name
                space_cidr = space.get("subnet") or space_cidr

    server_keys = PKITool.ensure_server_wireguard_keypair()
    with ConfigRepository() as cfg_repo:
        active_cfg = cfg_repo.get_active() or {}

    mode = (request.args.get("mode") or peer.get("transport_mode") or "direct").strip().lower()
    if mode not in ("direct", "wstunnel"):
        return response_error("Invalid transport mode. Must be 'direct' or 'wstunnel'.", code=400)

    host = (request.host or "localhost").split(":")[0]
    server_address = active_cfg.get("server_address") or "10.100.0.1/16"
    listen_port = int(active_cfg.get("listen_port") or 51820)
    public_port = int(active_cfg.get("public_port") or listen_port)
    raw_endpoint = (
        active_cfg.get("endpoint")
        or os.environ.get("WG_ENDPOINT")
        or host
    )
    cfg_mtu = active_cfg.get("mtu")
    wstunnel_enabled = bool(active_cfg.get("wstunnel_enabled", False))
    direct_endpoint = raw_endpoint if ":" in raw_endpoint else f"{raw_endpoint}:{public_port}"
    wstunnel_command = None
    wstunnel_url_resolved = None
    wstunnel_port = int(active_cfg.get("wstunnel_port") or 8080)
    wstunnel_path_prefix = (active_cfg.get("wstunnel_path_prefix") or "").strip().strip("/")

    if wstunnel_enabled or mode == "wstunnel":
        wstunnel_host = raw_endpoint.split(":")[0]
        raw_ws_url = (active_cfg.get("wstunnel_url") or "").strip()
        if not raw_ws_url:
            wstunnel_url_resolved = f"ws://{wstunnel_host}:{wstunnel_port}"
        else:
            if "://" not in raw_ws_url:
                raw_ws_url = f"ws://{raw_ws_url}"
            parsed_ws = urlparse(raw_ws_url)
            scheme = parsed_ws.scheme.lower()
            if scheme == "http":
                scheme = "ws"
            elif scheme == "https":
                scheme = "wss"
            netloc = parsed_ws.netloc
            if parsed_ws.port is None and scheme == "ws" and wstunnel_port and wstunnel_port != 80:
                netloc = f"{parsed_ws.hostname}:{wstunnel_port}"
            wstunnel_url_resolved = urlunparse((
                scheme,
                netloc,
                parsed_ws.path.rstrip("/"),
                "",
                "",
                "",
            ))

        wstunnel_command = WstunnelTool.build_client_command(
            wstunnel_url=wstunnel_url_resolved,
            local_udp_port=listen_port,
            wg_listen_port=listen_port,
            path_prefix=wstunnel_path_prefix,
        )

    if mode == "wstunnel":
        endpoint = f"127.0.0.1:{listen_port}"
        mtu = min(int(cfg_mtu), 1280) if cfg_mtu else 1280
    else:
        endpoint = direct_endpoint
        mtu = cfg_mtu

    env = _get_jinja_env()
    content = env.get_template("wireguard_client.j2").render(
        {
            "peer_name": peer["name"],
            "space_name": space_name,
            "space_cidr": space_cidr,
            "client_ip": peer["local_ip"],
            "client_private_key": peer.get("private_key") or "<PRIVATE_KEY>",
            "server_public_key": server_keys["public_key"],
            "server_ip": server_address.split("/")[0],
            "preshared_key": peer.get("preshared_key"),
            "endpoint": endpoint,
            "transport_mode": mode,
            "mtu": mtu,
            "dns": active_cfg.get("dns"),
            "persistent_keepalive": active_cfg.get("persistent_keepalive") or 25,
        }
    )

    filename = f"{peer['name']}.conf" if mode == "direct" else f"{peer['name']}-wstunnel.conf"
    if (request.args.get("format") or "").strip().lower() == "json":
        return response_data(
            {
                "mode": mode,
                "filename": filename,
                "config_content": content,
                "direct_endpoint": direct_endpoint,
                "wstunnel_enabled": wstunnel_enabled,
                "wstunnel_url": wstunnel_url_resolved if wstunnel_enabled else None,
                "wstunnel_port": wstunnel_port if wstunnel_enabled else None,
                "wstunnel_path_prefix": wstunnel_path_prefix if wstunnel_enabled else None,
                "wstunnel_command": wstunnel_command if wstunnel_enabled else None,
            }
        )

    return Response(
        content,
        status=200,
        mimetype="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@routes.route("/<peer_id>/regenerate-keys", methods=["POST"])
@has_any_authority()
def regenerate_keys(peer_id: str) -> Response:
    """Regenerate the WireGuard public/private keypair for a peer."""
    current_user_id = getattr(g, "upk", None)
    with PeerRepository() as dao:
        existing = dao.get_by_id(peer_id)
        if not existing:
            return response_error_404()
        if not _can_access_peer(existing, current_user_id):
            return response_error("Forbidden", code=403)

        keypair = PKITool.generate_wireguard_keypair()
        dao.update_by_id(
            peer_id,
            {
                "public_key": keypair["public_key"],
                "private_key": keypair["private_key"],
            },
        )
        updated = dao.get_by_id(peer_id)
        return response_data(_sanitize_peer(updated), schema=dao.schema)


@routes.route("/<peer_id>/regenerate-preshared-key", methods=["POST"])
@has_any_authority()
def regenerate_preshared_key(peer_id: str) -> Response:
    """Regenerate the WireGuard PresharedKey for a peer."""
    current_user_id = getattr(g, "upk", None)
    with PeerRepository() as dao:
        existing = dao.get_by_id(peer_id)
        if not existing:
            return response_error_404()
        if not _can_access_peer(existing, current_user_id):
            return response_error("Forbidden", code=403)

        preshared_key = PKITool.generate_preshared_key()
        dao.update_by_id(peer_id, {"preshared_key": preshared_key})
        updated = dao.get_by_id(peer_id)
        return response_data(_sanitize_peer(updated), schema=dao.schema)


@routes.route("/<peer_id>/sessions", methods=["GET"])
@has_any_authority()
def list_peer_sessions(peer_id: str) -> Response:
    """Return active session info and connection history for a peer."""
    current_user_id = getattr(g, "upk", None)
    with PeerRepository() as dao:
        peer = dao.get_by_id(peer_id)
        if not peer:
            return response_error_404()
        if not _can_access_peer(peer, current_user_id):
            return response_error("Forbidden", code=403)

    with SessionRepository() as session_repo:
        sessions = session_repo.find_all(
            "peer_id = ?", (peer_id,), order_by="created_at DESC"
        )
        history = session_repo.schema.dump(sessions, many=True) if session_repo.schema else sessions

    live_wg = WireGuardTool.read_wg_dump()
    wg_info = live_wg.get(peer.get("public_key", ""))
    active_db = next((s for s in history if s.get("state") == "activated"), None)
    active = None
    if wg_info and wg_info.get("connected"):
        active = {
            "connected": True,
            "remote_ip": wg_info.get("remote_ip"),
            "remote_port": wg_info.get("remote_port"),
            "bytes_received": (
                active_db.get("bytes_received", 0)
                if active_db
                else wg_info.get("bytes_received", 0)
            ),
            "bytes_sent": (
                active_db.get("bytes_sent", 0)
                if active_db
                else wg_info.get("bytes_sent", 0)
            ),
            "last_connected_at": (
                active_db.get("created_at")
                if active_db and active_db.get("created_at")
                else (
                    wg_info["last_connected_at"].isoformat()
                    if wg_info.get("last_connected_at")
                    else None
                )
            ),
        }
    elif active_db:
        active = {
            "connected": True,
            "remote_ip": active_db.get("remote_ip"),
            "remote_port": active_db.get("remote_port"),
            "bytes_received": active_db.get("bytes_received", 0),
            "bytes_sent": active_db.get("bytes_sent", 0),
            "last_connected_at": active_db.get("created_at"),
        }

    return response_data({"active": active, "history": history})

"""Operational tasks and initial database installation/seeding for LinkON."""

from datetime import datetime, timezone
from typing import Any, Dict, Tuple

import config
from api.repository.config_repository import ChangeRepository, ConfigRepository
from api.repository.peer_repository import PeerRepository
from api.repository.rule_repository import RuleRepository
from api.repository.session_repository import SessionRepository
from api.repository.space_repository import (
    SpaceMembershipRepository,
    SpaceRepository,
)
from api.repository.user_repository import UserRepository
from api.tools.pki_tool import PKITool
from api.tools.wireguard_tool import WireGuardTool
from middleware.logging_manager import logger


def _ensure_schemas_and_pki() -> None:
    """Create/migrate DuckDB schemas and ensure PKI and server WireGuard keypair."""
    with SpaceRepository() as dao:
        dao.create_schema()
    with ConfigRepository() as dao:
        dao.create_schema()
    with ChangeRepository() as dao:
        dao.create_schema()
    with SpaceMembershipRepository() as dao:
        dao.create_schema()
    with UserRepository() as dao:
        dao.create_schema()
    with PeerRepository() as dao:
        dao.create_schema()
    with RuleRepository() as dao:
        dao.create_schema()
    with SessionRepository() as dao:
        dao.create_schema()

    PKITool.ensure_server_wireguard_keypair()


def install() -> None:
    """Initialize LinkON DuckDB schema, PKI, and seed from /data/config.json."""
    logger.info("Installing LinkON")
    _ensure_schemas_and_pki()

    seed_path = WireGuardTool.resolve_seed_path()
    if seed_path:
        logger.info(f"DuckDB database created; seeding from {seed_path}")
        WireGuardTool.seed_from_config(seed_path)
    else:
        logger.info("No /data/config.json seed file found; applying default install")
        WireGuardTool.seed_default()

    WireGuardTool.start_server()


def start_server() -> None:
    """Start LinkON server using an existing DuckDB database."""
    logger.info("Starting LinkON server")
    _ensure_schemas_and_pki()
    WireGuardTool.start_server()


def _compute_wg_byte_deltas(
    latest_session: Dict[str, Any] | None, wg_rx: int, wg_tx: int
) -> Tuple[int, int]:
    """Compute per-sync rx/tx byte deltas from cumulative WireGuard counters."""
    if not latest_session:
        return wg_rx, wg_tx

    prev_wg_rx = latest_session.get("wg_bytes_received")
    if prev_wg_rx is None:
        prev_wg_rx = int(latest_session.get("bytes_received") or 0)
    prev_wg_tx = latest_session.get("wg_bytes_sent")
    if prev_wg_tx is None:
        prev_wg_tx = int(latest_session.get("bytes_sent") or 0)

    delta_rx = wg_rx - int(prev_wg_rx) if wg_rx >= int(prev_wg_rx) else wg_rx
    delta_tx = wg_tx - int(prev_wg_tx) if wg_tx >= int(prev_wg_tx) else wg_tx
    return delta_rx, delta_tx


def sync_peer_status(
    interface: str = "wg0", handshake_ttl_seconds: int = 180
) -> int:
    """Synchronize live peer handshake and per-session bytes in/out into DuckDB."""
    if config.WG_MODE == "virtual":
        logger.info("Starting sync_peer_status for userspace hub (WG_MODE=virtual)")
    else:
        logger.info(f"Starting sync_peer_status for interface '{interface}' (WG_MODE=native)")
    live_state = WireGuardTool.read_wg_dump(
        interface=interface, handshake_ttl_seconds=handshake_ttl_seconds
    )
    if not live_state:
        return 0

    updated_count = 0
    with PeerRepository() as peer_repo, SessionRepository() as session_repo:
        for pub_key, info in live_state.items():
            peer = peer_repo.get_by_public_key(pub_key)
            if not peer:
                continue

            is_connected = bool(info.get("connected"))
            wg_rx = int(info.get("bytes_received") or 0)
            wg_tx = int(info.get("bytes_sent") or 0)

            sessions = session_repo.get_all_by_peer_id(peer["id"])
            latest_session = sessions[0] if sessions else None
            is_active_session = (
                latest_session is not None
                and latest_session.get("state") == "activated"
            )
            delta_rx, delta_tx = _compute_wg_byte_deltas(latest_session, wg_rx, wg_tx)

            if is_connected and is_active_session:
                prev_ip = latest_session.get("remote_ip")
                prev_port = latest_session.get("remote_port")
                cur_ip = info.get("remote_ip")
                cur_port = info.get("remote_port")
                endpoint_changed = (
                    bool(prev_ip)
                    and bool(cur_ip)
                    and (str(prev_ip) != str(cur_ip) or prev_port != cur_port)
                )
                prev_wg_rx = latest_session.get("wg_bytes_received")
                prev_wg_tx = latest_session.get("wg_bytes_sent")
                counters_reset = (
                    (prev_wg_rx is not None and wg_rx < int(prev_wg_rx))
                    or (prev_wg_tx is not None and wg_tx < int(prev_wg_tx))
                )

                if endpoint_changed or counters_reset:
                    logger.info(
                        f"Reconnect detected for peer '{peer.get('name')}' ({peer.get('local_ip')}): "
                        f"closing session {latest_session['id']} ({prev_ip}:{prev_port}) and "
                        f"starting new session ({cur_ip}:{cur_port})"
                    )
                    session_repo.update_by_id(
                        latest_session["id"],
                        {"state": "disconnected"},
                    )
                    session_repo.persist(
                        {
                            "peer_id": peer["id"],
                            "local_ip": peer.get("local_ip"),
                            "remote_ip": cur_ip,
                            "remote_port": cur_port,
                            "bytes_received": delta_rx,
                            "bytes_sent": delta_tx,
                            "wg_bytes_received": wg_rx,
                            "wg_bytes_sent": wg_tx,
                            "state": "activated",
                            "created_at": info["last_connected_at"]
                            or datetime.now(timezone.utc),
                        }
                    )
                    updated_count += 1
                    continue

                new_rx = int(latest_session.get("bytes_received") or 0) + delta_rx
                new_tx = int(latest_session.get("bytes_sent") or 0) + delta_tx
                logger.info(
                    f"Updating active session for peer '{peer.get('name')}' ({peer.get('local_ip')}) "
                    f"endpoint={cur_ip}:{cur_port} "
                    f"session_rx={new_rx} session_tx={new_tx}"
                )
                session_repo.update_by_id(
                    latest_session["id"],
                    {
                        "remote_ip": cur_ip,
                        "remote_port": cur_port,
                        "bytes_received": new_rx,
                        "bytes_sent": new_tx,
                        "wg_bytes_received": wg_rx,
                        "wg_bytes_sent": wg_tx,
                    },
                )
                updated_count += 1
            elif is_connected and not is_active_session:
                logger.info(
                    f"Starting new session for peer '{peer.get('name')}' ({peer.get('local_ip')}) "
                    f"endpoint={info.get('remote_ip')}:{info.get('remote_port')} "
                    f"rx={delta_rx} tx={delta_tx}"
                )
                session_repo.persist(
                    {
                        "peer_id": peer["id"],
                        "local_ip": peer.get("local_ip"),
                        "remote_ip": info["remote_ip"],
                        "remote_port": info["remote_port"],
                        "bytes_received": delta_rx,
                        "bytes_sent": delta_tx,
                        "wg_bytes_received": wg_rx,
                        "wg_bytes_sent": wg_tx,
                        "state": "activated",
                        "created_at": info["last_connected_at"]
                        or datetime.now(timezone.utc),
                    }
                )
                updated_count += 1
            elif not is_connected and is_active_session:
                new_rx = int(latest_session.get("bytes_received") or 0) + delta_rx
                new_tx = int(latest_session.get("bytes_sent") or 0) + delta_tx
                logger.info(
                    f"Closing session for peer '{peer.get('name')}' ({peer.get('local_ip')}) "
                    f"session_rx={new_rx} session_tx={new_tx}"
                )
                session_repo.update_by_id(
                    latest_session["id"],
                    {
                        "state": "disconnected",
                        "remote_ip": info["remote_ip"],
                        "remote_port": info["remote_port"],
                        "bytes_received": new_rx,
                        "bytes_sent": new_tx,
                        "wg_bytes_received": wg_rx,
                        "wg_bytes_sent": wg_tx,
                    },
                )
                updated_count += 1

    return updated_count

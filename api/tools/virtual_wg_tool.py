"""Process manager and Unix-socket client for userspace WireGuard (WG_MODE=virtual)."""

import http.client
import json
import os
import shutil
import socket
import subprocess
import threading
import time
from datetime import datetime, timezone
from typing import Any, Dict, List

from api.repository.peer_repository import PeerRepository
from api.repository.rule_repository import RuleRepository
from middleware.logging_manager import logger

PID_FILE = "/tmp/linkon_wg_virtual.pid"
LOG_FILE = "/tmp/linkon_wg_virtual.log"
SOCK_PATH = "/tmp/linkon_wg_virtual.sock"


class _UnixHTTPConnection(http.client.HTTPConnection):
    """HTTPConnection over a local Unix domain socket."""

    def __init__(self, sock_path: str, timeout: float = 5.0):
        super().__init__("localhost", timeout=timeout)
        self._sock_path = sock_path

    def connect(self) -> None:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.settimeout(self.timeout)
        sock.connect(self._sock_path)
        self.sock = sock


class VirtualWgTool:
    """Manage the Go userspace WireGuard daemon when WG_MODE=virtual."""

    @staticmethod
    def _request(method: str, path: str, body: Dict[str, Any] | None = None) -> Dict[str, Any]:
        conn = _UnixHTTPConnection(SOCK_PATH, timeout=5.0)
        try:
            headers = {}
            raw_body = None
            if body is not None:
                raw_body = json.dumps(body).encode("utf-8")
                headers["Content-Type"] = "application/json"
            conn.request(method, path, body=raw_body, headers=headers)
            resp = conn.getresponse()
            data = resp.read().decode("utf-8")
            if resp.status >= 400:
                raise RuntimeError(f"virtual-wg {method} {path} returned {resp.status}: {data}")
            if not data or data == "ok":
                return {"ok": True}
            return json.loads(data)
        finally:
            conn.close()

    @classmethod
    def _is_healthy(cls) -> bool:
        if not os.path.exists(SOCK_PATH):
            return False
        try:
            cls._request("GET", "/health")
            return True
        except Exception:
            return False

    @classmethod
    def ensure_running(cls, mtu: int = 1280) -> List[str]:
        """Start the userspace WireGuard daemon if not already running."""
        logs: List[str] = []
        if cls._is_healthy():
            return logs

        bin_path = shutil.which("linkon-wg-userspace")
        if not bin_path:
            raise FileNotFoundError(
                "Binary 'linkon-wg-userspace' not found in PATH for WG_MODE=virtual"
            )

        log_fh = open(LOG_FILE, "a", encoding="utf-8")
        proc = subprocess.Popen(
            [bin_path, "--sock", SOCK_PATH, "--mtu", str(int(mtu or 1280))],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            start_new_session=True,
        )

        def _forward_logs() -> None:
            try:
                assert proc.stdout is not None
                for line in proc.stdout:
                    cleaned = line.rstrip()
                    if cleaned:
                        logger.info(cleaned)
                        log_fh.write(cleaned + "\n")
                        log_fh.flush()
            except Exception:
                pass
            finally:
                log_fh.close()

        threading.Thread(target=_forward_logs, daemon=True).start()
        with open(PID_FILE, "w", encoding="utf-8") as fh:
            fh.write(str(proc.pid))

        for _ in range(30):
            if cls._is_healthy():
                msg = f"[virtual-wg] Started userspace WireGuard daemon (pid={proc.pid})"
                logger.info(msg)
                logs.append(msg)
                return logs
            time.sleep(0.1)

        raise RuntimeError("[virtual-wg] Timed out waiting for control socket")

    @classmethod
    def sync_from_db(
        cls,
        server_private_key: str,
        listen_port: int,
        mtu: int = 1280,
    ) -> Dict[str, Any]:
        """Push active peers and intra-Space routing rules from DuckDB to the userspace daemon."""
        logs = cls.ensure_running(mtu=mtu)

        with PeerRepository() as peer_repo:
            peers_raw = peer_repo.get_all().get("data", [])
        with RuleRepository() as rule_repo:
            rules_raw = rule_repo.get_all().get("data", [])

        peers_by_id = {p["id"]: p for p in peers_raw if p.get("id") is not None}
        active_peers: List[Dict[str, Any]] = []
        for peer in peers_raw:
            if peer.get("is_active") is False:
                continue
            active_peers.append(
                {
                    "public_key": peer.get("public_key") or "",
                    "preshared_key": peer.get("preshared_key") or "",
                    "ip": peer.get("local_ip") or "",
                    "space_id": int(peer.get("space_id") or 0),
                }
            )

        acl_rules: List[Dict[str, Any]] = []
        for rule in rules_raw:
            if rule.get("is_active") is False:
                continue
            if (rule.get("rule_type") or rule.get("type") or "routing").lower() != "routing":
                continue
            src_peer = peers_by_id.get(rule.get("src_peer_id"))
            dst_peer = peers_by_id.get(rule.get("dst_peer_id"))
            if not src_peer or not dst_peer:
                continue
            if src_peer.get("is_active") is False or dst_peer.get("is_active") is False:
                continue
            acl_rules.append(
                {
                    "src_ip": src_peer.get("local_ip") or "",
                    "dst_ip": dst_peer.get("local_ip") or "",
                    "proto": (rule.get("proto") or "tcp").lower(),
                    "port": int(rule.get("port") or 0),
                }
            )

        res = cls._request(
            "POST",
            "/sync",
            {
                "private_key": server_private_key,
                "listen_port": int(listen_port),
                "peers": active_peers,
                "rules": acl_rules,
            },
        )
        msg = (
            f"[virtual-wg] Synchronized {res.get('peers', len(active_peers))} peer(s) "
            f"and {res.get('rules', len(acl_rules))} rule(s) in userspace"
        )
        logger.info(msg)
        logs.append(msg)
        return {"success": True, "logs": logs}

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """Return runtime status for the Go userspace WireGuard daemon."""
        pid = None
        if os.path.exists(PID_FILE):
            try:
                with open(PID_FILE, "r", encoding="utf-8") as fh:
                    pid_raw = fh.read().strip()
                if pid_raw.isdigit():
                    pid = int(pid_raw)
            except OSError:
                pid = None
        running = cls._is_healthy()
        return {
            "running": running,
            "pid": pid if running else None,
            "installed": bool(shutil.which("linkon-wg-userspace")),
        }

    @classmethod
    def read_dump(cls, handshake_ttl_seconds: int = 180) -> Dict[str, Dict[str, Any]]:
        """Read live peer handshake and rx/tx counters from the userspace daemon."""
        if not cls._is_healthy():
            return {}
        try:
            payload = cls._request("GET", "/dump")
        except Exception as err:
            logger.warning(f"Failed reading virtual-wg dump: {err}")
            return {}

        now_ts = int(datetime.now(timezone.utc).timestamp())
        peers_state: Dict[str, Dict[str, Any]] = {}
        for pub_key, info in (payload.get("peers") or {}).items():
            endpoint = (info.get("endpoint") or "").strip()
            latest_handshake = int(info.get("last_handshake_sec") or 0)
            rx_bytes = int(info.get("rx_bytes") or 0)
            tx_bytes = int(info.get("tx_bytes") or 0)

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

"""Privileged Unix-socket control daemon for WireGuard, iproute2, and nftables.

Allows the unprivileged wguser process to run network/firewall operations
without sudo or setuid binaries (compatible with no-new-privileges).
"""

import grp
import ipaddress
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
from types import SimpleNamespace
from typing import Any, Dict, List, Optional

_ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

SOCK_PATH = os.environ.get("GUNICORN_CTL_SOCKET", "/app/run/gunicorn-ctl.sock")

_IFACE_RE = re.compile(r"^[a-zA-Z0-9_.-]{1,15}$")
_ALLOWED_NFT_PATHS = re.compile(r"^/etc/nftables(?:\.conf|\.d/[a-zA-Z0-9_.-]+\.nft)$")


def _validate_iface(iface: Any) -> Optional[str]:
    val = str(iface or "").strip()
    return val if _IFACE_RE.match(val) else None


def _validate_nft_path(path: Any) -> Optional[str]:
    val = str(path or "").strip()
    return val if _ALLOWED_NFT_PATHS.match(val) else None


def _validate_cidr(addr: Any) -> Optional[str]:
    val = str(addr or "").strip()
    try:
        ipaddress.ip_interface(val)
        return val
    except ValueError:
        return None


def _build_command(action: str, params: Dict[str, Any]) -> Optional[List[str]]:
    if action in ("wg_show", "wg_show_dump", "wg_quick_up", "wg_quick_strip", "wg_syncconf"):
        iface = _validate_iface(params.get("interface"))
        if not iface:
            return None
        if action == "wg_show":
            return ["wg", "show", iface]
        if action == "wg_show_dump":
            return ["wg", "show", iface, "dump"]
        if action == "wg_quick_up":
            return ["wg-quick", "up", iface]
        if action == "wg_quick_strip":
            return ["wg-quick", "strip", iface]
        return ["wg", "syncconf", iface, "/dev/stdin"]

    if action == "ip_addr_replace":
        iface = _validate_iface(params.get("interface"))
        addr = _validate_cidr(params.get("addr"))
        if not iface or not addr:
            return None
        return ["ip", "addr", "replace", addr, "dev", iface]

    if action == "nft_list_table":
        return ["nft", "list", "table", "inet", "linkon_wg"]

    if action in ("nft_check", "nft_apply"):
        path = _validate_nft_path(params.get("path"))
        if not path:
            return None
        if action == "nft_check":
            return ["nft", "-c", "-f", path]
        return ["nft", "-f", path]

    return None


def run_ctl_action(
    action: str,
    params: Optional[Dict[str, Any]] = None,
    fallback_cmd: Optional[List[str]] = None,
    stdin_data: Optional[str] = None,
) -> subprocess.CompletedProcess:
    """Send a privileged action to gunicorn-ctl.sock, or run fallback_cmd directly."""
    params = params or {}
    if os.path.exists(SOCK_PATH):
        payload = {
            "action": action,
            "params": params,
            "stdin": stdin_data,
        }
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
                sock.settimeout(30)
                sock.connect(SOCK_PATH)
                sock.sendall(json.dumps(payload).encode("utf-8"))
                sock.shutdown(socket.SHUT_WR)
                chunks = []
                while True:
                    chunk = sock.recv(4096)
                    if not chunk:
                        break
                    chunks.append(chunk)
            resp = json.loads(b"".join(chunks).decode("utf-8", errors="replace"))
            return SimpleNamespace(
                returncode=int(resp.get("returncode", 1)),
                stdout=str(resp.get("stdout") or ""),
                stderr=str(resp.get("stderr") or ""),
            )
        except Exception as exc:
            return SimpleNamespace(returncode=1, stdout="", stderr=str(exc))

    cmd = fallback_cmd or _build_command(action, params)
    if not cmd:
        return SimpleNamespace(returncode=1, stdout="", stderr=f"Invalid action: {action}")
    return subprocess.run(
        cmd,
        input=stdin_data,
        capture_output=True,
        text=True,
        check=False,
    )


def _handle_request(raw: bytes) -> dict:
    try:
        payload = json.loads(raw.decode("utf-8", errors="replace"))
    except Exception:
        return {"returncode": 1, "stdout": "", "stderr": "Invalid JSON control payload"}

    action = (payload.get("action") or "").strip().lower()
    params = payload.get("params") or {}
    stdin_data = payload.get("stdin")
    if not isinstance(params, dict):
        return {"returncode": 1, "stdout": "", "stderr": "Invalid params"}

    cmd = _build_command(action, params)
    if not cmd:
        return {"returncode": 1, "stdout": "", "stderr": f"Unsupported or invalid action: {action}"}

    try:
        proc = subprocess.run(
            cmd,
            input=stdin_data,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return {
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except Exception as exc:
        return {"returncode": 1, "stdout": "", "stderr": str(exc)}


def _cleanup(signum=None, frame=None):
    try:
        if os.path.exists(SOCK_PATH):
            os.remove(SOCK_PATH)
    except OSError:
        pass
    if signum is not None:
        sys.exit(0)


def main():
    os.makedirs(os.path.dirname(SOCK_PATH), exist_ok=True)
    _cleanup()

    signal.signal(signal.SIGTERM, _cleanup)
    signal.signal(signal.SIGINT, _cleanup)

    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(SOCK_PATH)

    try:
        grp.getgrnam("wguser")
        shutil.chown(SOCK_PATH, user="root", group="wguser")
    except KeyError:
        pass
    os.chmod(SOCK_PATH, 0o660)
    srv.listen(16)

    while True:
        conn, _ = srv.accept()
        with conn:
            chunks = []
            while True:
                data = conn.recv(65536)
                if not data:
                    break
                chunks.append(data)
            raw = b"".join(chunks)
            if not raw:
                continue
            resp = _handle_request(raw)
            conn.sendall(json.dumps(resp).encode("utf-8"))


if __name__ == "__main__":
    main()

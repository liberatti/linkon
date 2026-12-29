"""Process manager and client command builder for wstunnel (WireGuard over WebSocket)."""

import os
import shutil
import signal
import subprocess
import threading
from typing import List, Optional

from middleware.logging_manager import logger

PID_FILE = "/tmp/linkon_wstunnel.pid"
LOG_FILE = "/tmp/linkon_wstunnel.log"


class WstunnelTool:
    """Manage the local wstunnel server process and generate client commands."""

    @staticmethod
    def _stop_existing() -> Optional[str]:
        """Stop any previously tracked wstunnel server process."""
        if not os.path.exists(PID_FILE):
            return None
        try:
            with open(PID_FILE, "r", encoding="utf-8") as fh:
                pid_raw = fh.read().strip()
            if pid_raw.isdigit():
                pid = int(pid_raw)
                os.kill(pid, signal.SIGTERM)
                return f"[wstunnel] Stopped previous server process (pid={pid})"
        except ProcessLookupError:
            pass
        except Exception as err:
            logger.warning(f"Failed stopping previous wstunnel process: {err}")
        finally:
            try:
                os.remove(PID_FILE)
            except OSError:
                pass
        return None

    @classmethod
    def sync_server(
        cls,
        enabled: bool,
        listen_port: int,
        wg_listen_port: int,
        path_prefix: Optional[str] = None,
    ) -> List[str]:
        """Start or stop the wstunnel server process according to active configuration."""
        logs: List[str] = []
        stopped_msg = cls._stop_existing()
        if stopped_msg:
            logs.append(stopped_msg)

        if not enabled:
            logs.append("[wstunnel] Disabled; WebSocket tunnel server is stopped")
            return logs

        wstunnel_bin = shutil.which("wstunnel")
        if not wstunnel_bin:
            msg = "[wstunnel] Binary 'wstunnel' not found in PATH; skipping WebSocket server startup"
            logger.warning(msg)
            logs.append(msg)
            return logs

        cmd = [
            wstunnel_bin,
            "server",
            "--websocket-mask-frame",
            "--restrict-to",
            f"127.0.0.1:{int(wg_listen_port)}",
        ]
        cleaned_prefix = (path_prefix or "").strip().strip("/")
        if cleaned_prefix:
            cmd.extend(["--restrict-http-upgrade-path-prefix", cleaned_prefix])
        cmd.append(f"ws://0.0.0.0:{int(listen_port)}")

        try:
            log_fh = open(LOG_FILE, "a", encoding="utf-8")
            proc = subprocess.Popen(
                cmd,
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
                            logger.info(f"[wstunnel] {cleaned}")
                            log_fh.write(cleaned + "\n")
                            log_fh.flush()
                except Exception:
                    pass
                finally:
                    log_fh.close()

            threading.Thread(target=_forward_logs, daemon=True).start()
            with open(PID_FILE, "w", encoding="utf-8") as fh:
                fh.write(str(proc.pid))
            msg = (
                f"[wstunnel] Started server on ws://0.0.0.0:{int(listen_port)} -> "
                f"127.0.0.1:{int(wg_listen_port)} (pid={proc.pid})"
            )
            logger.info(msg)
            logs.append(msg)
        except Exception as err:
            err_msg = f"[wstunnel] Failed to start server: {err}"
            logger.error(err_msg)
            logs.append(err_msg)

        return logs

    @staticmethod
    def get_status() -> dict:
        """Return runtime status for the local wstunnel server process."""
        pid = None
        running = False
        if os.path.exists(PID_FILE):
            try:
                with open(PID_FILE, "r", encoding="utf-8") as fh:
                    pid_raw = fh.read().strip()
                if pid_raw.isdigit():
                    candidate = int(pid_raw)
                    os.kill(candidate, 0)
                    pid = candidate
                    running = True
            except (ProcessLookupError, PermissionError, OSError):
                running = False
        return {
            "running": running,
            "pid": pid,
            "installed": bool(shutil.which("wstunnel")),
        }

    @staticmethod
    def build_client_command(
        wstunnel_url: str,
        local_udp_port: int,
        wg_listen_port: int,
        path_prefix: Optional[str] = None,
    ) -> str:
        """Build the wstunnel client CLI command for a peer."""
        parts = [
            "wstunnel",
            "client",
            "-L",
            f"udp://127.0.0.1:{int(local_udp_port)}:127.0.0.1:{int(wg_listen_port)}?timeout_sec=0",
        ]
        cleaned_prefix = (path_prefix or "").strip().strip("/")
        if cleaned_prefix:
            parts.extend(["--http-upgrade-path-prefix", cleaned_prefix])
        parts.append(wstunnel_url)
        return " ".join(parts)

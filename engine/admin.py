"""WireGuard and nftables dynamic administration with syntax check and rollback."""

import os
import shutil
import subprocess
from typing import Any, Dict, List

from api.gunicorn_controller import run_ctl_action
from engine.render import render_nftables_ports, validate_same_space
from middleware.logging_manager import logger


def _run_nft(args: List[str]):
    """Execute an nft command via gunicorn-ctl.sock or directly without sudo."""
    if len(args) >= 3 and args[0] == "-c" and args[1] == "-f":
        return run_ctl_action("nft_check", {"path": args[2]}, fallback_cmd=["nft", *args])
    if len(args) >= 2 and args[0] == "-f":
        return run_ctl_action("nft_apply", {"path": args[1]}, fallback_cmd=["nft", *args])
    return subprocess.run(["nft", *args], capture_output=True, text=True, check=False)


def sync_nftables_ports(
    rules: List[Dict[str, Any]],
    ports_conf_path: str = "/etc/nftables.d/linkon_ports.nft",
) -> bool:
    """
    Validate intra-Space rules, render modular nftables file, check syntax with `nft -c -f`,
    and apply atomically without dropping wg0 or established connections.
    Rolls back to the previous file if syntax validation or apply fails.
    """
    backup_path = f"{ports_conf_path}.bak"
    had_existing = os.path.exists(ports_conf_path)
    if had_existing:
        shutil.copy2(ports_conf_path, backup_path)

    try:
        render_nftables_ports(rules, output_path=ports_conf_path)

        check_res = _run_nft(["-c", "-f", ports_conf_path])
        if check_res.returncode != 0:
            raise RuntimeError(
                f"nftables syntax check failed: {check_res.stderr.strip()}"
            )

        apply_res = _run_nft(["-f", ports_conf_path])
        if apply_res.returncode != 0:
            raise RuntimeError(
                f"nftables apply failed: {apply_res.stderr.strip()}"
            )

        if os.path.exists(backup_path):
            os.remove(backup_path)
        logger.info(f"Applied {len(rules)} intra-Space nftables rule(s) via {ports_conf_path}")
        return True

    except Exception as err:
        logger.error(f"Rolling back {ports_conf_path} due to error: {err}")
        if had_existing and os.path.exists(backup_path):
            shutil.move(backup_path, ports_conf_path)
            _run_nft(["-f", ports_conf_path])
        elif not had_existing and os.path.exists(ports_conf_path):
            os.remove(ports_conf_path)
        raise


def allow_intra_space_port(
    existing_rules: List[Dict[str, Any]],
    src_ip: str,
    dst_ip: str,
    port: int,
    proto: str = "tcp",
    ports_conf_path: str = "/etc/nftables.d/linkon_ports.nft",
) -> List[Dict[str, Any]]:
    """
    Validate that src_ip and dst_ip belong to the same /24 Space, append the port rule
    if not already present, and apply atomically to nftables with rollback protection.
    """
    validate_same_space(src_ip, dst_ip)
    proto_norm = proto.strip().lower()
    new_rule = {"src_ip": src_ip, "dst_ip": dst_ip, "port": int(port), "proto": proto_norm}

    updated_rules = list(existing_rules)
    if new_rule not in updated_rules:
        updated_rules.append(new_rule)

    sync_nftables_ports(updated_rules, ports_conf_path=ports_conf_path)
    return updated_rules

"""Controller for Linkon global WireGuard configuration endpoints."""

import json
import os

from flask import Blueprint, Response, request
from marshmallow import ValidationError

from api.model.config_model import ConfigSchema
from api.repository.config_repository import ChangeRepository, ConfigRepository
from api.tools.wireguard_tool import WireGuardTool
from middleware.base_controller import (
    has_any_authority,
    response_data,
    response_error,
    response_error_parse,
)

routes = Blueprint("config", __name__)

_NON_MUTATING_CONFIG_SUFFIXES = ("/apply", "/import")


@routes.after_request
def track_config_changes(response: Response) -> Response:
    """Record pending configuration changes after successful mutating requests."""
    if (
        request.method in ("POST", "PUT", "PATCH", "DELETE")
        and response.status_code in (200, 201)
        and not request.path.endswith(_NON_MUTATING_CONFIG_SUFFIXES)
    ):
        with ChangeRepository() as change_dao:
            change_dao.record_change("config")
    return response


@routes.route("/changes", methods=["GET"])
@has_any_authority(authorities=["viewer", "admin", "superuser"])
def get_changes() -> Response:
    """List pending configuration changes awaiting apply."""
    with ChangeRepository() as change_dao:
        changes = change_dao.list_changes()
        return response_data(
            {
                "data": changes,
                "pending": [c["name"] for c in changes],
                "count": len(changes),
            }
        )


def _default_config() -> dict:
    host = (request.host or "localhost").split(":")[0]
    return {
        "id": ConfigRepository.DEFAULT_ID,
        "endpoint": os.environ.get("WG_ENDPOINT") or host,
        "public_port": int(os.environ.get("WG_PUBLIC_PORT", 51820)),
        "listen_port": 51820,
        "server_address": "10.100.0.1/16",
        "dns": None,
        "persistent_keepalive": 25,
        "mtu": 1420,
        "wstunnel_enabled": False,
        "wstunnel_port": int(os.environ.get("WSTUNNEL_PORT", 8080)),
        "wstunnel_url": os.environ.get("WSTUNNEL_URL"),
        "wstunnel_path_prefix": os.environ.get("WSTUNNEL_PATH_PREFIX"),
    }


@routes.route("", methods=["GET"])
@has_any_authority(authorities=["admin", "superuser"])
def get_config() -> Response:
    """Retrieve the active global WireGuard configuration."""
    with ConfigRepository() as dao:
        cfg = dao.get_active() or _default_config()
        return response_data(cfg, schema=dao.schema)


@routes.route("", methods=["PUT"])
@has_any_authority(authorities=["superuser"])
def update_config() -> Response:
    """Update the active global WireGuard configuration (superuser only)."""
    try:
        dto = ConfigSchema().load(request.json or {})
        with ConfigRepository() as dao:
            saved = dao.save_active(dto)
            return response_data(saved, schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/status", methods=["GET"])
@has_any_authority(authorities=["viewer", "admin", "superuser"])
def get_services_status() -> Response:
    """Retrieve runtime status for wireguard, wstunnel, and userspace services."""
    try:
        return response_data(WireGuardTool.get_services_status())
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/dashboard", methods=["GET"])
@has_any_authority(authorities=["viewer", "admin", "superuser"])
def get_dashboard_summary() -> Response:
    """Retrieve live dashboard summary including connected peers, spaces, pending changes, and services."""
    try:
        return response_data(WireGuardTool.get_dashboard_summary())
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/apply", methods=["POST"])
@has_any_authority(authorities=["superuser"])
def apply_config() -> Response:
    """Render and apply WireGuard and nftables configuration, returning execution logs."""
    try:
        result = WireGuardTool.apply_server_config()
        if result.get("success"):
            with ChangeRepository() as change_dao:
                change_dao.clear_all()
        status_code = 200 if result.get("success") else 500
        return response_data(result, status_code=status_code)
    except Exception as err:
        return response_data(
            {"success": False, "logs": [str(err)]},
            status_code=500,
        )


@routes.route("/export", methods=["GET"])
@has_any_authority(authorities=["superuser"])
def export_config() -> Response:
    """Export basic global config or full Linkon backup as config.json."""
    try:
        scope = (request.args.get("scope") or "full").strip().lower()
        if scope not in ("basic", "full"):
            return response_error(
                msg="Invalid export scope. Must be 'basic' or 'full'.", code=400
            )
        payload = WireGuardTool.export_to_config(scope=scope)
        filename = "config-basic.json" if scope == "basic" else "config.json"
        return Response(
            json.dumps(payload, indent=2),
            status=200,
            mimetype="application/json",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )
    except ValueError as err:
        return response_error(msg=str(err), code=400)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/import", methods=["POST"])
@has_any_authority(authorities=["superuser"])
def import_config() -> Response:
    """Import basic global config or clear and re-seed from a full config.json payload."""
    try:
        seed_data = None
        if "file" in request.files:
            raw_bytes = request.files["file"].read()
            seed_data = json.loads(raw_bytes.decode("utf-8"))
        else:
            seed_data = request.get_json(silent=True)

        if not isinstance(seed_data, dict):
            return response_error(msg="Invalid config.json payload", code=400)

        imported_scope = WireGuardTool.import_from_config(seed_data)
        with ChangeRepository() as change_dao:
            change_dao.clear_all()
        return response_data({"success": True, "scope": imported_scope})
    except ValidationError as err:
        return response_error_parse(err)
    except (ValueError, json.JSONDecodeError) as err:
        return response_error(msg=str(err), code=400)
    except Exception as err:
        return response_error(msg=str(err), code=500)

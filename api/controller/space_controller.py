import logging
import re
from datetime import datetime, timezone
from flask import Blueprint, request, Response, g
from marshmallow import ValidationError

from api.model.rule_model import RuleSchema
from api.model.space_model import SpaceSchema
from api.repository.config_repository import ChangeRepository
from api.repository.peer_repository import PeerRepository
from api.repository.rule_repository import RuleRepository
from api.repository.session_repository import SessionRepository
from api.repository.space_repository import SpaceRepository, SpaceMembershipRepository
from engine.render import validate_same_space
from middleware.base_controller import (
    has_any_authority,
    response_data,
    response_data_list,
    response_data_removed,
    response_error,
    response_error_404,
    response_error_parse,
)

from api.repository.user_repository import UserRepository

logger = logging.getLogger(__name__)

routes = Blueprint("space", __name__)


@routes.after_request
def track_space_and_rule_changes(response: Response) -> Response:
    """Record pending space or rule changes after successful mutating requests."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status_code in (200, 201):
        module_name = "rule" if "/rules" in request.path else "space"
        with ChangeRepository() as change_dao:
            change_dao.record_change(module_name)
    return response


@routes.route("", methods=["GET"])
@has_any_authority()
def search() -> Response:
    """
    Search and list spaces with pagination.

    Returns:
        Response: JSON response containing paginated spaces
    """
    payload = getattr(g, "user_payload", None) or {}
    user_id = payload.get("sub")
    authorities = set(payload.get("authorities") or [])
    if payload.get("role"):
        authorities.add(payload["role"])
    is_admin = bool({"admin", "superuser"} & authorities)

    with SpaceRepository() as dao:
        result = dao.get_all() if is_admin else dao.get_all_from_user({"id": user_id})
        if result and result.get("metadata", {}).get("total_elements", 0) > 0:
            return response_data(result, schema=dao.pageSchema)
        return response_data(
            {"metadata": {"page": 1, "per_page": 10, "total_elements": 0}, "data": []},
            schema=dao.pageSchema,
        )


@routes.route("/<space_id>", methods=["GET"])
@has_any_authority(authorities=["admin", "superuser"])
def get(space_id: str) -> Response:
    """
    Retrieve a specific space by ID.

    Args:
        space_id: The unique identifier of the space

    Returns:
        Response: JSON response containing the space data or 404 error
    """
    with SpaceRepository() as dao:
        space = dao.get_by_id(space_id)
        if space:
            return response_data(space, schema=dao.schema)
        return response_error_404()


@routes.route("", methods=["POST"])
@has_any_authority(authorities=["superuser"])
def save() -> Response:
    """
    Create a new space.

    Returns:
        Response: JSON response containing the created space or validation error
    """
    try:
        with SpaceRepository() as dao:
            dto = dao.json_load(request.json or {})

            # Check duplicate name
            if dto.get("name") and dao.get_by_name(dto["name"]):
                return response_error(
                    f"Space '{dto['name']}' already exists", code=409
                )

            now = datetime.now(timezone.utc).isoformat()
            payload = getattr(g, "user_payload", None) or {}
            user_id = payload.get("sub")
            dto["created_at"] = now
            dto["updated_at"] = now
            if user_id:
                dto["owner_id"] = user_id

            pk = dao.persist(dto)
            if user_id:
                with SpaceMembershipRepository(
                    auto_commit=False, conn=dao.conn
                ) as spm_repo:
                    spm_repo.persist(
                        {
                            "space": {"id": pk},
                            "user": {"id": user_id},
                            "role": "owner",
                        }
                    )
            if dao.auto_commit:
                dao.commit()
            created = dao.get_by_id(pk) or dto
            return response_data(created, schema=dao.schema, status_code=201)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<space_id>", methods=["PUT"])
@has_any_authority(authorities=["superuser"])
def update(space_id: str) -> Response:
    """
    Update an existing space.

    Args:
        space_id: The unique identifier of the space to update

    Returns:
        Response: JSON response containing the updated space or error message
    """
    try:
        with SpaceRepository() as dao:
            existing = dao.get_by_id(space_id)
            if not existing:
                return response_error_404()

            dto = dao.json_load(request.json or {})
            if dto.get("name"):
                duplicate = dao.get_by_name(dto["name"])
                if duplicate and str(duplicate.get("id")) != str(existing.get("id")):
                    return response_error(
                        f"Space '{dto['name']}' already exists", code=409
                    )
            dto["updated_at"] = datetime.now(timezone.utc).isoformat()

            dao.update_by_id(space_id, dto)
            updated = dao.get_by_id(space_id) or dto
            return response_data(updated, schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<space_id>", methods=["PATCH"])
@has_any_authority(authorities=["superuser"])
def partial_update(space_id: str) -> Response:
    """
    Partially update a space.

    Args:
        space_id: The unique identifier of the space to update

    Returns:
        Response: JSON response containing the updated space or error message
    """
    try:
        with SpaceRepository() as dao:
            existing = dao.get_by_id(space_id)
            if not existing:
                return response_error_404()

            dto = SpaceSchema(partial=True).load(request.json or {})
            if dto.get("name"):
                duplicate = dao.get_by_name(dto["name"])
                if duplicate and str(duplicate.get("id")) != str(existing.get("id")):
                    return response_error(
                        f"Space '{dto['name']}' already exists", code=409
                    )
            dto["updated_at"] = datetime.now(timezone.utc).isoformat()

            dao.update_by_id(space_id, dto)
            updated = dao.get_by_id(space_id)
            return response_data(updated, schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<space_id>", methods=["DELETE"])
@has_any_authority(authorities=["superuser"])
def delete(space_id: str) -> Response:
    """Delete a space by ID along with its peers, sessions, rules, and memberships."""
    with (
        SpaceRepository() as dao,
        PeerRepository() as peer_repo,
        SessionRepository() as session_repo,
        RuleRepository() as rule_repo,
        SpaceMembershipRepository() as spm_repo,
    ):
        existing = dao.get_by_id(space_id)
        if not existing:
            return response_error_404()

        sid = existing["id"]
        for peer in peer_repo.get_all_by_space_id(sid):
            session_repo.delete_by_peer_id(peer["id"])
        peer_repo.delete("space_id = ?", (sid,))
        rule_repo.delete_by_space_id(sid)
        spm_repo.delete("space_id = ?", (sid,))

        if dao.delete_by_id(sid):
            return response_data_removed(space_id)
        return response_error_404()


@routes.route("/activate", methods=["GET"])
@has_any_authority()
def activate_space():
    try:
        payload = getattr(g, "user_payload", None) or {}
        upk = payload.get("sub")
        if not upk:
            logger.warning("activate_space: Token inválido ou ausente")
            return response_error("Token inválido ou ausente", code=401)

        username = (
            payload.get("username")
            or payload.get("email")
            or "user"
        )
        with UserRepository(auto_commit=False) as user_repo:
            user = user_repo.get_by_id(upk)
            if not user:
                user_repo.persist(
                    {
                        "id": upk,
                        "username": username,
                        "email": payload.get("email"),
                        "first_name": payload.get("given_name"),
                        "last_name": payload.get("family_name"),
                    }
                )
            with SpaceRepository(
                auto_commit=False, conn=user_repo.conn
            ) as space_repo:
                user_spaces = space_repo.get_all_from_user({"id": upk})
                is_superuser = (
                    payload.get("role") == "superuser"
                    or "superuser" in (payload.get("authorities") or [])
                )
                if not user_spaces.get("data") and is_superuser:
                    spk = space_repo.persist(
                        {
                            "name": f"@{username}'s space",
                            "description": "Default space",
                            "owner_id": upk,
                        }
                    )
                    with SpaceMembershipRepository(
                        auto_commit=False, conn=user_repo.conn
                    ) as spm_repo:
                        spm_repo.persist(
                            {
                                "space": {"id": spk},
                                "user": {"id": upk},
                                "role": "owner",
                            }
                        )
            user_repo.conn.commit()

        with SpaceRepository() as space_repo:
            spaces = space_repo.get_all_from_user({"id": upk})
            return response_data(
                spaces, schema=space_repo.pageSchema, status_code=200
            )
    except Exception as err:
        logger.error(f"activate_space error: {err}", exc_info=True)
        return response_error(msg=str(err), code=500)


def _is_space_owner(space: dict, user_id: str) -> bool:
    """Verify whether the current user is an admin/superuser or the owner of the given space."""
    payload = getattr(g, "user_payload", None) or {}
    authorities = set(payload.get("authorities") or [])
    if payload.get("role"):
        authorities.add(payload["role"])
    if bool({"admin", "superuser"} & authorities):
        return True
    if not space or not user_id:
        return False
    if space.get("owner_id") and str(space["owner_id"]) == str(user_id):
        return True
    with SpaceMembershipRepository() as spm_repo:
        membership = spm_repo.find_one(
            "CAST(space_id AS VARCHAR) = CAST(? AS VARCHAR) AND user_id = ? AND role = ?",
            (space["id"], str(user_id), "owner"),
        )
        return membership is not None


@routes.route("/<int:space_id>/rules", methods=["GET"])
@has_any_authority()
def list_rules(space_id: int) -> Response:
    """List all WireGuard access rules belonging to a Space."""
    with SpaceRepository() as space_repo:
        if not space_repo.get_by_id(space_id):
            return response_error_404()
    with RuleRepository() as rule_repo:
        rules = rule_repo.get_all_by_space_id(space_id)
        return response_data_list(rules, schema=rule_repo.schema)


_TARGET_HOST_RE = re.compile(r"^[a-zA-Z0-9._-]{1,255}$")


def _validate_and_prepare_rule(space_id: int, dto: dict) -> tuple[dict | None, tuple | None]:
    """Validate rule peers/ports/targets for a Space and normalize fields."""
    rule_type = dto.get("rule_type") or "routing"
    dto["rule_type"] = rule_type

    with PeerRepository() as peer_repo:
        if rule_type == "host":
            target_host = str(dto.get("target_host") or "").strip()
            if not target_host or not _TARGET_HOST_RE.match(target_host):
                return None, response_error(
                    "A valid target host (IP or DNS name) is required for host rules",
                    code=400,
                )
            src_peer_id = dto.get("src_peer_id") or None
            if src_peer_id:
                src_peer = peer_repo.get_by_id(src_peer_id)
                if not src_peer:
                    return None, response_error("Source peer not found", code=404)
                if str(src_peer.get("space_id")) != str(space_id):
                    return None, response_error(
                        "Rules can only reference peers belonging to this Space",
                        code=403,
                    )
            dto["src_peer_id"] = src_peer_id
            dto["dst_peer_id"] = None
            dto["target_host"] = target_host
            dto["listen_port"] = dto.get("listen_port") or dto["port"]
            return dto, None

        if not dto.get("dst_peer_id"):
            return None, response_error("Destination peer is required", code=400)
        dst_peer = peer_repo.get_by_id(dto["dst_peer_id"])
        if not dst_peer:
            return None, response_error("Destination peer not found", code=404)
        if str(dst_peer.get("space_id")) != str(space_id):
            return None, response_error("Rules can only reference peers belonging to this Space", code=403)

        if rule_type == "routing":
            if not dto.get("src_peer_id"):
                return None, response_error("Source peer is required for routing rules", code=400)
            if dto["src_peer_id"] == dto["dst_peer_id"]:
                return None, response_error("Source and destination peers must differ", code=400)
            src_peer = peer_repo.get_by_id(dto["src_peer_id"])
            if not src_peer:
                return None, response_error("Source peer not found", code=404)
            if str(src_peer.get("space_id")) != str(space_id):
                return None, response_error("Rules can only reference peers belonging to this Space", code=403)
            validate_same_space(src_peer["local_ip"], dst_peer["local_ip"])
            dto["listen_port"] = None
            dto["target_host"] = None
        else:
            dto["src_peer_id"] = None
            dto["target_host"] = None
            dto["listen_port"] = dto.get("listen_port") or dto["port"]

    return dto, None


@routes.route("/<int:space_id>/rules", methods=["POST"])
@has_any_authority()
def create_rule(space_id: int) -> Response:
    """Create a Space-scoped access rule (Space owner only, Space peers only)."""
    user_id = getattr(g, "upk", None)
    with SpaceRepository() as space_repo:
        space = space_repo.get_by_id(space_id)
        if not space:
            return response_error_404()
        if not _is_space_owner(space, user_id):
            return response_error("Only the Space owner can create access rules", code=403)

    try:
        body = dict(request.json or {})
        body["space_id"] = space_id
        dto = RuleSchema().load(body)
        prepared, err_resp = _validate_and_prepare_rule(space_id, dto)
        if err_resp is not None:
            return err_resp

        with RuleRepository() as rule_repo:
            prepared["created_by"] = user_id
            rk = rule_repo.persist(prepared)
            created = rule_repo.get_by_id(rk)
            return response_data(created, schema=rule_repo.schema, status_code=201)
    except ValidationError as err:
        return response_error_parse(err)
    except ValueError as err:
        return response_error(msg=str(err), code=400)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<int:space_id>/rules/<rule_id>", methods=["PUT"])
@has_any_authority()
def update_rule(space_id: int, rule_id: str) -> Response:
    """Update a Space-scoped access rule (Space owner only)."""
    user_id = getattr(g, "upk", None)
    with SpaceRepository() as space_repo:
        space = space_repo.get_by_id(space_id)
        if not space:
            return response_error_404()
        if not _is_space_owner(space, user_id):
            return response_error("Only the Space owner can update access rules", code=403)

    with RuleRepository() as rule_repo:
        existing = rule_repo.get_by_id(rule_id)
        if not existing or str(existing.get("space_id")) != str(space_id):
            return response_error_404()

    try:
        body = dict(request.json or {})
        body["space_id"] = space_id
        dto = RuleSchema().load(body)
        prepared, err_resp = _validate_and_prepare_rule(space_id, dto)
        if err_resp is not None:
            return err_resp

        with RuleRepository() as rule_repo:
            rule_repo.update_by_id(rule_id, prepared)
            updated = rule_repo.get_by_id(rule_id)
            return response_data(updated, schema=rule_repo.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except ValueError as err:
        return response_error(msg=str(err), code=400)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<int:space_id>/rules/<rule_id>/status", methods=["PATCH"])
@has_any_authority()
def toggle_rule_status(space_id: int, rule_id: str) -> Response:
    """Enable or disable a Space-scoped access rule (Space owner only)."""
    user_id = getattr(g, "upk", None)
    with SpaceRepository() as space_repo:
        space = space_repo.get_by_id(space_id)
        if not space:
            return response_error_404()
        if not _is_space_owner(space, user_id):
            return response_error("Only the Space owner can update access rules", code=403)

    with RuleRepository() as rule_repo:
        existing = rule_repo.get_by_id(rule_id)
        if not existing or str(existing.get("space_id")) != str(space_id):
            return response_error_404()

        body = request.json or {}
        if "is_active" not in body or not isinstance(body["is_active"], bool):
            return response_error("Field 'is_active' (boolean) is required", code=400)

        rule_repo.update_by_id(rule_id, {"is_active": body["is_active"]})
        updated = rule_repo.get_by_id(rule_id)
        return response_data(updated, schema=rule_repo.schema)


@routes.route("/<int:space_id>/rules/<rule_id>", methods=["DELETE"])
@has_any_authority()
def delete_rule(space_id: int, rule_id: str) -> Response:
    """Delete a Space-scoped access rule (Space owner only)."""
    user_id = getattr(g, "upk", None)
    with SpaceRepository() as space_repo:
        space = space_repo.get_by_id(space_id)
        if not space:
            return response_error_404()
        if not _is_space_owner(space, user_id):
            return response_error("Only the Space owner can delete access rules", code=403)

    with RuleRepository() as rule_repo:
        rule = rule_repo.get_by_id(rule_id)
        if not rule or str(rule.get("space_id")) != str(space_id):
            return response_error_404()
        rule_repo.delete_by_id(rule_id)
        return response_data_removed(rule_id)

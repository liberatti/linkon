"""Controller for local user management endpoints."""

from flask import Blueprint, Response, g, request
from marshmallow import ValidationError

from api.model.auth_model import UserCreateSchema, UserUpdateSchema
from api.repository.user_repository import UserRepository
from api.services.auth_service import AuthService
from middleware.base_controller import (
    get_pagination,
    has_any_authority,
    response_data,
    response_data_removed,
    response_error,
    response_error_404,
    response_error_parse,
)

routes = Blueprint("user", __name__)

_ROLE_AUTHORITIES = {
    "superuser": ["superuser", "admin", "viewer"],
    "admin": ["admin", "viewer"],
    "viewer": ["viewer"],
}


def _sanitize_user(user: dict) -> dict:
    data = dict(user)
    data.pop("password_hash", None)
    return data


@routes.route("", methods=["GET"])
@has_any_authority(authorities=["admin", "superuser"])
def search() -> Response:
    """List local users with optional pagination."""
    pagination = get_pagination()
    with UserRepository() as dao:
        result = dao.get_all(pagination=pagination)
        result["data"] = [_sanitize_user(u) for u in result.get("data", [])]
        return response_data(result, schema=dao.pageSchema)


@routes.route("/<user_id>", methods=["GET"])
@has_any_authority(authorities=["admin", "superuser"])
def get(user_id: str) -> Response:
    """Retrieve a specific user by ID."""
    with UserRepository() as dao:
        user = dao.get_by_id(user_id)
        if not user:
            return response_error_404()
        return response_data(_sanitize_user(user), schema=dao.schema)


@routes.route("", methods=["POST"])
@has_any_authority(authorities=["admin", "superuser"])
def save() -> Response:
    """Create a new local user."""
    try:
        dto = UserCreateSchema().load(request.json or {})
        username = dto["username"].strip()
        email = dto["email"].strip().lower()
        role = dto.get("role", "admin")

        with UserRepository() as dao:
            if dao.get_by_username(username):
                return response_error("Username already exists", code=409)
            if dao.get_by_email(email):
                return response_error("Email already exists", code=409)

            uid = dao.persist(
                {
                    "username": username,
                    "email": email,
                    "password_hash": AuthService.hash_password(dto["password"]),
                    "first_name": dto.get("first_name"),
                    "last_name": dto.get("last_name"),
                    "role": role,
                    "authorities": _ROLE_AUTHORITIES.get(role, ["viewer"]),
                    "is_active": dto.get("is_active", True),
                }
            )
            created = dao.get_by_id(uid)
            return response_data(
                _sanitize_user(created), schema=dao.schema, status_code=201
            )
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<user_id>", methods=["PUT"])
@has_any_authority(authorities=["admin", "superuser"])
def update(user_id: str) -> Response:
    """Update an existing local user."""
    try:
        dto = UserUpdateSchema().load(request.json or {})
        with UserRepository() as dao:
            existing = dao.get_by_id(user_id)
            if not existing:
                return response_error_404()

            update_data = {}
            if "email" in dto:
                email = dto["email"].strip().lower()
                other = dao.get_by_email(email)
                if other and str(other.get("id")) != str(user_id):
                    return response_error("Email already exists", code=409)
                update_data["email"] = email
            if "first_name" in dto:
                update_data["first_name"] = dto["first_name"]
            if "last_name" in dto:
                update_data["last_name"] = dto["last_name"]
            if "is_active" in dto:
                update_data["is_active"] = dto["is_active"]
            if "role" in dto:
                role = dto["role"]
                update_data["role"] = role
                update_data["authorities"] = _ROLE_AUTHORITIES.get(role, ["viewer"])
            if dto.get("password"):
                update_data["password_hash"] = AuthService.hash_password(dto["password"])

            dao.update_by_id(user_id, update_data)
            updated = dao.get_by_id(user_id)
            return response_data(_sanitize_user(updated), schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<user_id>", methods=["DELETE"])
@has_any_authority(authorities=["admin", "superuser"])
def delete(user_id: str) -> Response:
    """Delete a local user by ID (cannot delete self)."""
    if str(user_id) == str(getattr(g, "upk", "")):
        return response_error("Cannot delete your own account", code=400)
    with UserRepository() as dao:
        existing = dao.get_by_id(user_id)
        if not existing:
            return response_error_404()
        dao.delete_by_id(user_id)
        return response_data_removed(user_id)

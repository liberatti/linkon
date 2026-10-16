import logging
from datetime import datetime, timezone
from flask import Blueprint, request, Response, g
from marshmallow import ValidationError

from api.model.project_model import ProjectSchema
from api.repository.project_repository import ProjectRepository
from middleware.base_controller import (
    get_pagination,
    has_any_authority,
    response_data,
    response_data_removed,
    response_error,
    response_error_404,
    response_error_parse,
    response_ok,
)

from api.services.oauth_service import KeycloakAuthService
from api.repository.user_repository import UserRepository
from api.repository.project_repository import ProjectMembershipRepository

logger = logging.getLogger(__name__)

routes = Blueprint("project", __name__)


@routes.route("", methods=["GET"])
@has_any_authority()
def search() -> Response:
    """
    Search and list projects with pagination.

    Returns:
        Response: JSON response containing paginated projects
    """
    payload = getattr(g, "user_payload", None) or {}
    user_id = payload.get("sub")

    with ProjectRepository() as dao:
        result = dao.get_all_from_user({"id": user_id})
        if result and result.get("metadata", {}).get("total_elements", 0) > 0:
            return response_data(result, schema=dao.pageSchema)
        return response_data(
            {"metadata": {"page": 1, "per_page": 10, "total_elements": 0}, "data": []},
            schema=dao.pageSchema,
        )


@routes.route("/<project_id>", methods=["GET"])
@has_any_authority(authorities=["viewer", "admin", "superuser"])
def get(project_id: str) -> Response:
    """
    Retrieve a specific project by ID.

    Args:
        project_id: The unique identifier of the project

    Returns:
        Response: JSON response containing the project data or 404 error
    """
    with ProjectRepository() as dao:
        project = dao.get_by_id(project_id)
        if project:
            return response_data(project, schema=dao.schema)
        return response_error_404()


@routes.route("", methods=["POST"])
@has_any_authority(authorities=["admin", "superuser"])
def save() -> Response:
    """
    Create a new project.

    Returns:
        Response: JSON response containing the created project or validation error
    """
    try:
        with ProjectRepository() as dao:
            dto = dao.json_load(request.json or {})

            # Check duplicate name
            if dto.get("name") and dao.get_by_name(dto["name"]):
                return response_error(
                    f"Project '{dto['name']}' already exists", code=409
                )

            now = datetime.now(timezone.utc).isoformat()
            dto["created_at"] = now
            dto["updated_at"] = now

            pk = dao.persist(dto)
            created = dao.get_by_id(pk) or dto
            return response_data(created, schema=dao.schema, status_code=201)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<project_id>", methods=["PUT"])
@has_any_authority(authorities=["admin", "superuser"])
def update(project_id: str) -> Response:
    """
    Update an existing project.

    Args:
        project_id: The unique identifier of the project to update

    Returns:
        Response: JSON response containing the updated project or error message
    """
    try:
        with ProjectRepository() as dao:
            existing = dao.get_by_id(project_id)
            if not existing:
                return response_error_404()

            dto = dao.json_load(request.json or {})
            dto["updated_at"] = datetime.now(timezone.utc).isoformat()

            dao.update_by_id(project_id, dto)
            updated = dao.get_by_id(project_id) or dto
            return response_data(updated, schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<project_id>", methods=["PATCH"])
@has_any_authority(authorities=["admin", "superuser"])
def partial_update(project_id: str) -> Response:
    """
    Partially update a project.

    Args:
        project_id: The unique identifier of the project to update

    Returns:
        Response: JSON response containing the updated project or error message
    """
    try:
        with ProjectRepository() as dao:
            existing = dao.get_by_id(project_id)
            if not existing:
                return response_error_404()

            dto = ProjectSchema(partial=True).load(request.json or {})
            dto["updated_at"] = datetime.now(timezone.utc).isoformat()

            dao.update_by_id(project_id, dto)
            updated = dao.get_by_id(project_id)
            return response_data(updated, schema=dao.schema)
    except ValidationError as err:
        return response_error_parse(err)
    except Exception as err:
        return response_error(msg=str(err), code=500)


@routes.route("/<project_id>", methods=["DELETE"])
@has_any_authority(authorities=["admin", "superuser"])
def delete(project_id: str) -> Response:
    """
    Delete a project by ID.

    Args:
        project_id: The unique identifier of the project to delete

    Returns:
        Response: Success message or 404 error
    """
    with ProjectRepository() as dao:
        result = dao.delete_by_id(project_id)
        if result:
            return response_data_removed(project_id)
        return response_error_404()


@routes.route("/activate", methods=["GET"])
def activate_space():
    try:
        with KeycloakAuthService() as auth_service:
            token = auth_service.get_access_token_from_request()
            payload = auth_service.get_payload(token)
            if not payload:
                logger.warning("activate_space: Token inválido ou ausente")
                return response_error("Token inválido ou ausente", code=401)
            if payload.get("email_verified"):
                upk = payload["sub"]
                username = (
                    payload.get("preferred_username")
                    or payload.get("username")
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
                    with ProjectRepository(
                        auto_commit=False, connection=user_repo.conn
                    ) as project_repo:
                        user_projects = project_repo.get_all_from_user({"id": upk})
                        if not user_projects.get("data"):
                            pjk = project_repo.persist(
                                {
                                    "name": f"@{username}'s space",
                                    "description": "Default space",
                                }
                            )
                            with ProjectMembershipRepository(
                                auto_commit=False, connection=user_repo.conn
                            ) as pjm_repo:
                                pjm_repo.persist(
                                    {
                                        "project": {"id": pjk},
                                        "user": {"id": upk},
                                        "role": "owner",
                                    }
                                )
                    user_repo.conn.commit()

                with ProjectRepository() as project_repo:
                    projects = project_repo.get_all_from_user({"id": upk})
                    return response_data(
                        projects, schema=project_repo.pageSchema, status_code=200
                    )
            else:
                logger.warning(
                    f"activate_space: Email not verified for sub={payload.get('sub')}"
                )
                return response_error("User not verified", code=403)
        return response_error("User not active", code=403)
    except Exception as err:
        logger.error(f"activate_space error: {err}", exc_info=True)
        return response_error(msg=str(err), code=500)

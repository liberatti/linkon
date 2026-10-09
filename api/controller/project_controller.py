"""REST Controller for managing Project entities."""

from datetime import datetime, timezone
from flask import Blueprint, request, Response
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

routes = Blueprint("project", __name__)


@routes.route("", methods=["GET"])
@has_any_authority(authorities=["viewer", "admin", "superuser"])
def search() -> Response:
    """
    Search and list projects with pagination.

    Returns:
        Response: JSON response containing paginated projects
    """
    with ProjectRepository() as dao:
        result = dao.get_all(pagination=get_pagination())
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

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import config
from api.model.project_model import ProjectSchema, ProjectMembershipSchema
from middleware.postgres_db import PostgresRepository

logger = logging.getLogger(__name__)


class ProjectRepository(PostgresRepository):
    """Data Access Object for project management in PostgreSQL."""

    def __init__(self, auto_commit=True, connection=None):
        super().__init__(
            table_name="projects",
            schema=ProjectSchema,
            auto_commit=auto_commit,
            connection=connection,
        )

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id SERIAL PRIMARY KEY,
                name TEXT,
                description TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """
        )

    def from_dict(self, project: dict) -> dict:
        """Convert a project dictionary to database columns before persisting."""
        if not project:
            return project
        data = {
            "name": project.get("name"),
            "description": project.get("description"),
        }
        if "created_at" in project:
            data["created_at"] = project["created_at"]
        if "updated_at" in project:
            data["updated_at"] = project["updated_at"]
        return data

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        return super().to_dict(row)

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Persist a project dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        vo.update({"updated_at": now})
        if "id" not in vo:
            vo.update({"created_at": now})
        return super().persist(vo, return_row=return_row)

    def get_all_from_user(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """Get all projects for a specific user."""
        user_id = user.get("id")
        query = f"""
        SELECT p.*
        FROM {self.table_name} p
        JOIN project_memberships pm ON p.id::text = pm.project_id::text
        WHERE pm.user_id = %s
        """
        rs = self._query(query, params=(user_id,), fetch=True)
        rows = [self.to_dict(row) for row in (rs or [])]
        total = len(rows)
        pagination = {
            "total_elements": total,
            "total_pages": 1,
            "page": 1,
            "per_page": max(total, 10),
        }
        return {
            "metadata": pagination,
            "data": rows,
        }


class ProjectMembershipRepository(PostgresRepository):
    """Data Access Object for project management in PostgreSQL."""

    def __init__(self, auto_commit=True, connection=None):
        super().__init__(
            table_name="project_memberships",
            schema=ProjectMembershipSchema,
            auto_commit=auto_commit,
            connection=connection,
        )

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                project_id INTEGER,
                user_id TEXT,
                role TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """
        )

    def from_dict(self, membership: dict) -> dict:
        """Convert a project dictionary to database columns before persisting."""
        if not membership:
            return membership
        project = membership.get("project")
        user = membership.get("user")
        project_id = (
            project.get("id")
            if isinstance(project, dict)
            else (project or membership.get("project_id"))
        )
        user_id = (
            user.get("id")
            if isinstance(user, dict)
            else (user or membership.get("user_id"))
        )
        data = {
            "project_id": project_id,
            "user_id": user_id,
            "role": membership.get("role"),
        }
        if "created_at" in membership:
            data["created_at"] = membership["created_at"]
        if "updated_at" in membership:
            data["updated_at"] = membership["updated_at"]
        return data

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        res = super().to_dict(row)
        if isinstance(res, dict):
            res["project"] = {"id": res.get("project_id")}
            res["user"] = {"id": res.get("user_id")}
        return res

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Persist a project dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        vo.update({"updated_at": now})
        if "id" not in vo:
            vo.update({"created_at": now})
        return super().persist(vo, return_row=return_row)

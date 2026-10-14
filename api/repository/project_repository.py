import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import config
from api.model.project_model import ProjectSchema, ProjectMembershipSchema
from middleware.postgres_db import PostgresRepository

logger = logging.getLogger(__name__)


class ProjectRepository(PostgresRepository):
    """Data Access Object for project management in PostgreSQL."""

    def __init__(self):
        super().__init__(table_name="projects", schema=ProjectSchema)

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id SERIAL PRIMARY KEY,
                owner_id TEXT,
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
        owner = project.get("owner") or {}
        data = {
            "name": project.get("name"),
            "description": project.get("description"),
            "owner_id": owner.get("id"),
        }
        return data

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        res = super().to_dict(row)
        res["owner"] = {"id": res.get("owner_id")}
        return res

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Persist a project dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        vo.update({"updated_at": now})
        if "id" not in vo:
            vo.update({"created_at": now})
        return super().persist(vo, return_row=return_row)


class ProjectMembershipRepository(PostgresRepository):
    """Data Access Object for project management in PostgreSQL."""

    def __init__(self):
        super().__init__(
            table_name="project_memberships", schema=ProjectMembershipSchema
        )
        self.project_repo = ProjectRepository()

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                project_id TEXT,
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
        return {
            "project_id": membership.get("project").get("id"),
            "user_id": membership.get("user").get("id"),
            "role": membership.get("role"),
        }

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        res = super().to_dict(row)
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

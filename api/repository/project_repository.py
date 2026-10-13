import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import config
from api.model.project_model import ProjectSchema
from middleware.postgres_db import PostgresRepository

logger = logging.getLogger(__name__)


class ProjectRepository(PostgresRepository):
    """Data Access Object for project management in PostgreSQL."""

    def __init__(self):
        super().__init__(table_name="projects", schema=ProjectSchema)
        self.create_schema()

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id SERIAL PRIMARY KEY,
                name TEXT UNIQUE,
                description TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """
        )

    def from_dict(project: dict) -> dict:
        """Convert a user dictionary to a project dictionary."""
        owner_id = None
        if "owner" in project:
            owner_id = project.pop("owner")["id"]

        return {
            "name": project.get("name"),
            "description": project.get("description"),
            "owner_id": owner_id,
        }

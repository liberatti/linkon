import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import config
from api.model.project_model import ProjectSchema
from middleware.postgres_db import PostgresRepository

logger = logging.getLogger(__name__)


class UserRepository(PostgresRepository):
    """Data Access Object for project management in PostgreSQL."""

    def __init__(self):
        super().__init__(table_name="users", schema=ProjectSchema)
        self.create_schema()

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id TEXT PRIMARY KEY,
                email TEXT,
                email_verified BOOLEAN,
                family_name TEXT,
                given_name TEXT,
                name TEXT,
                preferred_username TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """
        )

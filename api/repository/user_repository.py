import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import config
from api.model.oauth_model import UserSchema
from middleware.postgres_db import PostgresRepository

logger = logging.getLogger(__name__)


class UserRepository(PostgresRepository):
    """Data Access Object for user management in PostgreSQL."""

    def __init__(self, auto_commit=True, connection=None):
        super().__init__(
            table_name="users",
            schema=UserSchema,
            auto_commit=auto_commit,
            connection=connection,
        )

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                id TEXT PRIMARY KEY,
                username TEXT,
                email TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP
            );
            """
        )

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Persist a user dictionary to database."""
        if "created_at" not in vo:
            vo.update({"created_at": datetime.now(timezone.utc)})
        return super().persist(vo, return_row=return_row)

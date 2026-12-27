"""Data Access Object for user management in DuckDB."""

import json
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import config
from api.model.auth_model import UserSchema
from middleware.common_utils import gen_random_string
from middleware.repository.duck_db import DuckDAO


class UserRepository(DuckDAO):
    """Data Access Object for user management in DuckDB."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="users",
            schema=UserSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id VARCHAR(12),
                username VARCHAR,
                email VARCHAR,
                password_hash VARCHAR,
                first_name VARCHAR,
                last_name VARCHAR,
                role VARCHAR DEFAULT 'admin',
                authorities VARCHAR DEFAULT '[]',
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP
            );
            """
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS {self.raw_table_name_or_name}_pk ON {self.table_name}(_id)"
            if hasattr(self, "raw_table_name_or_name")
            else f"CREATE UNIQUE INDEX IF NOT EXISTS users_pk ON {self.table_name}(_id)"
        )

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare user dictionary before persisting."""
        if not vo:
            return vo
        data = dict(vo)
        if "id" in data:
            data["_id"] = data.pop("id")
        if isinstance(data.get("authorities"), (list, dict)):
            data["authorities"] = json.dumps(data["authorities"])
        return super().from_dict(data)

    def to_dict(self, row: Any) -> Any:
        """Transform database row into domain dictionary."""
        res = super().to_dict(row)
        if isinstance(res, dict):
            if "_id" in res:
                res["id"] = res.pop("_id")
            if isinstance(res.get("authorities"), str):
                try:
                    res["authorities"] = json.loads(res["authorities"])
                except Exception:
                    res["authorities"] = []
        return res

    def persist(self, vo: Dict[str, Any]) -> Any:
        """Persist a user dictionary to database."""
        data = dict(vo)
        if not data.get("id") and not data.get("_id"):
            data["id"] = gen_random_string(12)
        if "created_at" not in data:
            data["created_at"] = datetime.now(timezone.utc)
        return super().persist(data)

    def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Retrieve a user by username."""
        return self.find_one("LOWER(username) = LOWER(?)", (username,))

    def get_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Retrieve a user by email."""
        return self.find_one("LOWER(email) = LOWER(?)", (email,))

    def get_by_identifier(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Retrieve a user by username or email."""
        return self.find_one(
            "LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
            (identifier, identifier),
        )

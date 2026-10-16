import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import config
from api.model.space_model import SpaceSchema, SpaceMembershipSchema
from middleware.postgres_db import PostgresRepository

logger = logging.getLogger(__name__)


class SpaceRepository(PostgresRepository):
    """Data Access Object for space management in PostgreSQL."""

    def __init__(self, auto_commit=True, connection=None):
        super().__init__(
            table_name="spaces",
            schema=SpaceSchema,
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

    def from_dict(self, space: dict) -> dict:
        """Convert a space dictionary to database columns before persisting."""
        if not space:
            return space
        data = {
            "name": space.get("name"),
            "description": space.get("description"),
        }
        if "created_at" in space:
            data["created_at"] = space["created_at"]
        if "updated_at" in space:
            data["updated_at"] = space["updated_at"]
        return data

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        return super().to_dict(row)

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Persist a space dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        vo.update({"updated_at": now})
        if "id" not in vo:
            vo.update({"created_at": now})
        return super().persist(vo, return_row=return_row)

    def get_all_from_user(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """Get all spaces for a specific user."""
        user_id = user.get("id")
        query = f"""
        SELECT s.*
        FROM {self.table_name} s
        JOIN space_memberships sm ON s.id::text = sm.space_id::text
        WHERE sm.user_id = %s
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


class SpaceMembershipRepository(PostgresRepository):
    """Data Access Object for space membership management in PostgreSQL."""

    def __init__(self, auto_commit=True, connection=None):
        super().__init__(
            table_name="space_memberships",
            schema=SpaceMembershipSchema,
            auto_commit=auto_commit,
            connection=connection,
        )

    def create_schema(self):
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                space_id INTEGER,
                user_id TEXT,
                role TEXT,
                created_at TEXT,
                updated_at TEXT
            );
            """
        )

    def from_dict(self, membership: dict) -> dict:
        """Convert a space membership dictionary to database columns before persisting."""
        if not membership:
            return membership
        space = membership.get("space")
        user = membership.get("user")
        space_id = (
            space.get("id")
            if isinstance(space, dict)
            else (space or membership.get("space_id"))
        )
        user_id = (
            user.get("id")
            if isinstance(user, dict)
            else (user or membership.get("user_id"))
        )
        data = {
            "space_id": space_id,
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
            res["space"] = {"id": res.get("space_id")}
            res["user"] = {"id": res.get("user_id")}
        return res

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Persist a space membership dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        vo.update({"updated_at": now})
        if "id" not in vo:
            vo.update({"created_at": now})
        return super().persist(vo, return_row=return_row)

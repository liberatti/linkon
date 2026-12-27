"""Data Access Object for space management in DuckDB."""

import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import config
from api.model.space_model import SpaceMembershipSchema, SpaceSchema
from middleware.repository.duck_db import DuckDAO

logger = logging.getLogger(__name__)


class SpaceRepository(DuckDAO):
    """Data Access Object for space management in DuckDB."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="spaces",
            schema=SpaceSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR,
                description VARCHAR,
                subnet VARCHAR,
                owner_id VARCHAR,
                created_at VARCHAR,
                updated_at VARCHAR
            );
            """
        )
        for col_sql in (
            f"ALTER TABLE {self.table_name} ADD COLUMN subnet VARCHAR",
            f"ALTER TABLE {self.table_name} ADD COLUMN owner_id VARCHAR",
        ):
            try:
                self.ddl(col_sql)
            except Exception:
                pass

    def from_dict(self, space: dict) -> dict:
        """Convert a space dictionary to database columns before persisting."""
        if not space:
            return space
        data = {
            "name": space.get("name"),
            "description": space.get("description"),
        }
        if "subnet" in space:
            data["subnet"] = space["subnet"]
        if "owner_id" in space:
            data["owner_id"] = space["owner_id"]
        if "id" in space:
            data["_id"] = space["id"]
        if "created_at" in space:
            data["created_at"] = space["created_at"]
        if "updated_at" in space:
            data["updated_at"] = space["updated_at"]
        return data

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        res = super().to_dict(row)
        if isinstance(res, dict) and "_id" in res:
            res["id"] = res.pop("_id")
        return res

    def persist(self, vo: Dict[str, Any]) -> Any:
        """Persist a space dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        data = dict(vo)
        data["updated_at"] = now
        if "id" not in data and "_id" not in data:
            data["created_at"] = now
        return super().persist(data)

    def get_all_from_user(self, user: Dict[str, Any]) -> Dict[str, Any]:
        """Get all spaces for a specific user."""
        user_id = user.get("id")
        query = f"""
        SELECT s.*
        FROM {self.table_name} s
        JOIN space_memberships sm ON CAST(s._id AS VARCHAR) = CAST(sm.space_id AS VARCHAR)
        WHERE sm.user_id = ?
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


class SpaceMembershipRepository(DuckDAO):
    """Data Access Object for space membership management in DuckDB."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="space_memberships",
            schema=SpaceMembershipSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id INTEGER PRIMARY KEY AUTOINCREMENT,
                space_id INTEGER,
                user_id VARCHAR,
                role VARCHAR,
                created_at VARCHAR,
                updated_at VARCHAR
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
        if "id" in membership:
            data["_id"] = membership["id"]
        if "created_at" in membership:
            data["created_at"] = membership["created_at"]
        if "updated_at" in membership:
            data["updated_at"] = membership["updated_at"]
        return data

    def to_dict(self, row: Any) -> Any:
        """Convert a database row dictionary to schema-compatible format."""
        res = super().to_dict(row)
        if isinstance(res, dict):
            if "_id" in res:
                res["id"] = res.pop("_id")
            res["space"] = {"id": res.get("space_id")}
            res["user"] = {"id": res.get("user_id")}
        return res

    def persist(self, vo: Dict[str, Any]) -> Any:
        """Persist a space membership dictionary to database."""
        now = datetime.now(timezone.utc).isoformat()
        data = dict(vo)
        data["updated_at"] = now
        if "id" not in data and "_id" not in data:
            data["created_at"] = now
        return super().persist(data)

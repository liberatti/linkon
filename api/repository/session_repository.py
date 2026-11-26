"""Data Access Object for VPN session management in DuckDB."""

from datetime import datetime, timezone
from math import ceil
from typing import Any, Dict, List, Optional

import config
from api.model.session_model import SessionSchema
from middleware.common_utils import gen_random_string
from middleware.repository.duck_db import DuckDAO


class SessionRepository(DuckDAO):
    """Data Access Object for VPN sessions."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        """Initialize SessionRepository instance."""
        super().__init__(
            db_path=config.DB_PATH,
            table_name="sessions",
            schema=SessionSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        """Create the sessions table schema and primary key index if not exists."""
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id VARCHAR(12),
                user_id VARCHAR,
                peer_id VARCHAR(12),
                remote_port INTEGER,
                remote_ip VARCHAR(100),
                local_ip VARCHAR(100),
                state VARCHAR(64),
                created_at TIMESTAMP,
                bytes_received BIGINT DEFAULT 0,
                bytes_sent BIGINT DEFAULT 0,
                wg_bytes_received BIGINT DEFAULT 0,
                wg_bytes_sent BIGINT DEFAULT 0
            );
            """
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS sessions_pk ON {self.table_name}(_id)"
        )
        for alter_sql in (
            f"ALTER TABLE {self.table_name} ADD COLUMN peer_id VARCHAR(12)",
            f"ALTER TABLE {self.table_name} ADD COLUMN wg_bytes_received BIGINT DEFAULT 0",
            f"ALTER TABLE {self.table_name} ADD COLUMN wg_bytes_sent BIGINT DEFAULT 0",
        ):
            try:
                self.ddl(alter_sql)
            except Exception:
                pass

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare value object dictionary before persisting."""
        if not vo:
            return vo
        data = dict(vo)
        if "id" in data:
            data["_id"] = data.pop("id")
        return super().from_dict(data)

    def to_dict(self, row: Any) -> Any:
        """Transform database row into domain dictionary."""
        res = super().to_dict(row)
        if isinstance(res, dict) and "_id" in res:
            res["id"] = res.pop("_id")
        return res

    def persist(self, vo: Dict[str, Any]) -> Any:
        """Persist a new VPN session record."""
        data = dict(vo)
        if not data.get("id") and not data.get("_id"):
            data["id"] = gen_random_string(12)
        if "created_at" not in data:
            data["created_at"] = datetime.now(timezone.utc)
        return super().persist(data)

    def delete_by_user_id(self, user_id: str) -> bool:
        """Delete all VPN sessions for a given user ID."""
        return self.delete("user_id = ?", (user_id,))

    def get_all_by_user_id(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieve all VPN sessions assigned to a user ID."""
        return self.find_all("user_id = ?", (user_id,))

    def get_by_user_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve active VPN session for a given user ID."""
        return self.find_one("user_id = ? AND state = ?", (user_id, "activated"))

    def get_all_by_peer_id(self, peer_id: str) -> List[Dict[str, Any]]:
        """Retrieve all VPN sessions assigned to a peer ID ordered by most recent."""
        return self.find_all("peer_id = ?", (peer_id,), order_by="created_at DESC")

    def get_by_peer_id(self, peer_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve active VPN session for a given peer ID."""
        return self.find_one("peer_id = ? AND state = ?", (peer_id, "activated"))

    def query_all(
        self, page: Optional[int] = None, per_page: Optional[int] = None
    ) -> Dict[str, Any]:
        """Query sessions with optional pagination."""
        pagination = None
        if page and per_page:
            pagination = {"page": page, "per_page": per_page}
        result = self.get_all(pagination=pagination)
        metadata = result["metadata"]
        total_elements = metadata.get("total_elements", 0)
        p_size = metadata.get("per_page", total_elements) or 1
        metadata["total_pages"] = ceil(total_elements / p_size) if p_size > 0 else 0
        return result

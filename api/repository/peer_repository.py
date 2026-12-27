"""Data Access Object for WireGuard peer management in DuckDB."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import config
from api.model.peer_model import PeerSchema
from middleware.common_utils import gen_random_string
from middleware.repository.duck_db import DuckDAO


class PeerRepository(DuckDAO):
    """Data Access Object for WireGuard peers (1 user -> N peers)."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="peers",
            schema=PeerSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        """Create the peers table schema and primary key index if not exists."""
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id VARCHAR(12),
                user_id VARCHAR,
                space_id INTEGER,
                name VARCHAR,
                local_ip VARCHAR(100),
                public_key VARCHAR(128),
                private_key VARCHAR(128),
                preshared_key VARCHAR(128),
                transport_mode VARCHAR(32) DEFAULT 'direct',
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP,
                updated_at TIMESTAMP
            );
            """
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS peers_pk ON {self.table_name}(_id)"
        )
        try:
            self.ddl(
                f"ALTER TABLE {self.table_name} ADD COLUMN transport_mode VARCHAR(32) DEFAULT 'direct'"
            )
        except Exception:
            pass

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare peer dictionary before persisting."""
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
        """Persist a new WireGuard peer record."""
        now = datetime.now(timezone.utc)
        data = dict(vo)
        if not data.get("id") and not data.get("_id"):
            data["id"] = gen_random_string(12)
        if "created_at" not in data:
            data["created_at"] = now
        data["updated_at"] = now
        return super().persist(data)

    def get_all_by_user_id(self, user_id: str) -> List[Dict[str, Any]]:
        """Retrieve all WireGuard peers belonging to a user."""
        return self.find_all("user_id = ?", (user_id,))

    def get_all_by_space_id(self, space_id: int) -> List[Dict[str, Any]]:
        """Retrieve all WireGuard peers assigned to a Space."""
        return self.find_all("space_id = ?", (space_id,))

    def get_by_user_and_name(self, user_id: str, name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific peer by user ID and peer name."""
        return self.find_one(
            "user_id = ? AND LOWER(name) = LOWER(?)", (user_id, name)
        )

    def get_by_space_and_name(self, space_id: int, name: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific peer by Space ID and peer name."""
        return self.find_one(
            "space_id = ? AND LOWER(name) = LOWER(?)", (space_id, name)
        )

    def get_by_public_key(self, public_key: str) -> Optional[Dict[str, Any]]:
        """Retrieve a peer by its WireGuard public key."""
        return self.find_one("public_key = ?", (public_key,))

    def get_by_local_ip(self, local_ip: str) -> Optional[Dict[str, Any]]:
        """Retrieve a peer by its overlay IPv4 address."""
        return self.find_one("local_ip = ?", (local_ip,))

    def delete_by_user_id(self, user_id: str) -> bool:
        """Delete all peers belonging to a given user ID."""
        return self.delete("user_id = ?", (user_id,))

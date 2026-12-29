"""Data Access Object for Space-scoped WireGuard access rules in DuckDB."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import config
from api.model.rule_model import RuleSchema
from middleware.common_utils import gen_random_string
from middleware.repository.duck_db import DuckDAO


class RuleRepository(DuckDAO):
    """Data Access Object for Space-scoped intra-Space port access rules."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="rules",
            schema=RuleSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        """Create the rules table schema and primary key index if not exists."""
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id VARCHAR(12),
                space_id INTEGER,
                rule_type VARCHAR(16) DEFAULT 'routing',
                src_peer_id VARCHAR(12),
                dst_peer_id VARCHAR(12),
                target_host VARCHAR(255),
                proto VARCHAR(8),
                listen_port INTEGER,
                port INTEGER,
                is_active BOOLEAN DEFAULT TRUE,
                created_by VARCHAR,
                created_at TIMESTAMP
            );
            """
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS rules_pk ON {self.table_name}(_id)"
        )
        for alter_sql in (
            f"ALTER TABLE {self.table_name} ADD COLUMN rule_type VARCHAR(16) DEFAULT 'routing'",
            f"ALTER TABLE {self.table_name} ADD COLUMN listen_port INTEGER",
            f"ALTER TABLE {self.table_name} ADD COLUMN target_host VARCHAR(255)",
            f"ALTER TABLE {self.table_name} ADD COLUMN is_active BOOLEAN DEFAULT TRUE",
        ):
            try:
                self.ddl(alter_sql)
            except Exception:
                pass

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare rule dictionary before persisting."""
        if not vo:
            return vo
        data = dict(vo)
        if "id" in data:
            data["_id"] = data.pop("id")
        return super().from_dict(data)

    def to_dict(self, row: Any) -> Any:
        """Transform database row into domain dictionary."""
        res = super().to_dict(row)
        if isinstance(res, dict):
            if "_id" in res:
                res["id"] = res.pop("_id")
            if res.get("is_active") is None:
                res["is_active"] = True
        return res

    def persist(self, vo: Dict[str, Any]) -> Any:
        """Persist a new Space access rule."""
        data = dict(vo)
        if not data.get("id") and not data.get("_id"):
            data["id"] = gen_random_string(12)
        if data.get("is_active") is None:
            data["is_active"] = True
        if "created_at" not in data:
            data["created_at"] = datetime.now(timezone.utc)
        return super().persist(data)

    def get_all_by_space_id(self, space_id: int) -> List[Dict[str, Any]]:
        """Retrieve all access rules belonging to a Space."""
        return self.find_all("space_id = ?", (space_id,))

    def delete_by_space_id(self, space_id: int) -> bool:
        """Delete all access rules belonging to a Space."""
        return self.delete("space_id = ?", (space_id,))

    def delete_by_peer_id(self, peer_id: str) -> bool:
        """Delete all access rules referencing a peer as source or destination."""
        return self.delete("src_peer_id = ? OR dst_peer_id = ?", (peer_id, peer_id))

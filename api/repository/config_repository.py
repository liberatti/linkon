"""Data Access Object for Linkon global configuration in DuckDB."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import config
from api.model.config_model import ChangeSchema, ConfigSchema
from middleware.repository.duck_db import DuckDAO


class ConfigRepository(DuckDAO):
    """Data Access Object for global WireGuard configuration."""

    DEFAULT_ID = "default"

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="config",
            schema=ConfigSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        """Create the config table schema and primary key index if not exists."""
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id VARCHAR(12),
                endpoint VARCHAR(255),
                public_port INTEGER DEFAULT 51820,
                listen_port INTEGER DEFAULT 51820,
                server_address VARCHAR(64) DEFAULT '10.100.0.1/16',
                dns VARCHAR(255),
                persistent_keepalive INTEGER DEFAULT 25,
                mtu INTEGER DEFAULT 1420,
                wstunnel_enabled BOOLEAN DEFAULT FALSE,
                wstunnel_port INTEGER DEFAULT 8080,
                wstunnel_url VARCHAR(255),
                wstunnel_path_prefix VARCHAR(128),
                updated_at TIMESTAMP
            );
            """
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS config_pk ON {self.table_name}(_id)"
        )
        for alter_stmt in (
            f"ALTER TABLE {self.table_name} ADD COLUMN public_port INTEGER DEFAULT 51820",
            f"ALTER TABLE {self.table_name} ADD COLUMN wstunnel_enabled BOOLEAN DEFAULT FALSE",
            f"ALTER TABLE {self.table_name} ADD COLUMN wstunnel_port INTEGER DEFAULT 8080",
            f"ALTER TABLE {self.table_name} ADD COLUMN wstunnel_url VARCHAR(255)",
            f"ALTER TABLE {self.table_name} ADD COLUMN wstunnel_path_prefix VARCHAR(128)",
        ):
            try:
                self.ddl(alter_stmt)
            except Exception:
                pass

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare config dictionary before persisting."""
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

    def get_active(self) -> Optional[Dict[str, Any]]:
        """Retrieve the active global configuration."""
        return self.get_by_id(self.DEFAULT_ID)

    def save_active(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update the active global configuration."""
        data = dict(vo)
        data["updated_at"] = datetime.now(timezone.utc)
        existing = self.get_active()
        if existing:
            self.update_by_id(self.DEFAULT_ID, data)
        else:
            data["id"] = self.DEFAULT_ID
            self.persist(data)
        return self.get_active() or data


class ChangeRepository(DuckDAO):
    """Tracks pending configuration changes awaiting WireGuard/nftables apply."""

    def __init__(self, auto_commit: bool = True, conn: Optional[Any] = None):
        super().__init__(
            db_path=config.DB_PATH,
            table_name="config_changes",
            schema=ChangeSchema,
            auto_commit=auto_commit,
            conn=conn,
        )

    def create_schema(self) -> None:
        """Create the config_changes table schema if it does not exist."""
        self.ddl(
            f"""
            CREATE TABLE IF NOT EXISTS {self.table_name} (
                _id VARCHAR(12),
                name VARCHAR(64),
                updated_at TIMESTAMP
            );
            """
        )
        self.ddl(
            f"CREATE UNIQUE INDEX IF NOT EXISTS config_changes_name_idx ON {self.table_name}(name)"
        )

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        if not vo:
            return vo
        data = dict(vo)
        if "id" in data:
            data["_id"] = data.pop("id")
        return super().from_dict(data)

    def to_dict(self, row: Any) -> Any:
        res = super().to_dict(row)
        if isinstance(res, dict) and "_id" in res:
            res["id"] = res.pop("_id")
        return res

    def record_change(self, name: str) -> None:
        """Idempotently record a pending change for a given module name."""
        normalized = (name or "").strip().lower()
        if not normalized:
            return
        now = datetime.now(timezone.utc)
        existing = self.find_one("LOWER(name) = LOWER(?)", (normalized,))
        if existing:
            self.update_by_id(existing["id"], {"updated_at": now})
        else:
            self.persist({"id": normalized[:12], "name": normalized, "updated_at": now})

    def list_changes(self) -> List[Dict[str, Any]]:
        """Return all pending changes ordered by module name."""
        res = self.get_all()
        rows = res.get("data", []) if isinstance(res, dict) else []
        return sorted(rows, key=lambda item: str(item.get("name") or ""))

    def clear_all(self) -> None:
        """Clear all pending change markers after a successful apply."""
        self.delete("1=1")

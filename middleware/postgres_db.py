"""PostgreSQL Data Access Object (DAO) for Linkon with Marshmallow schema and pagination support."""

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple, Type, Union

from marshmallow import Schema, fields

import psycopg2
import psycopg2.extras
import psycopg2.pool

import config

import threading

logger = logging.getLogger(__name__)

_connection_pool: Optional[psycopg2.pool.ThreadedConnectionPool] = None
_pool_lock = threading.Lock()


def get_connection_pool() -> psycopg2.pool.ThreadedConnectionPool:
    """Returns or initializes the singleton ThreadedConnectionPool."""
    global _connection_pool
    if _connection_pool is None or _connection_pool.closed:
        with _pool_lock:
            if _connection_pool is None or _connection_pool.closed:
                db_url = getattr(config, "DATABASE_URL", None)
                if db_url:
                    _connection_pool = psycopg2.pool.ThreadedConnectionPool(
                        minconn=1,
                        maxconn=20,
                        dsn=db_url,
                        cursor_factory=psycopg2.extras.RealDictCursor,
                    )
                else:
                    _connection_pool = psycopg2.pool.ThreadedConnectionPool(
                        minconn=1,
                        maxconn=20,
                        host=getattr(config, "POSTGRES_HOST", "localhost"),
                        port=getattr(config, "POSTGRES_PORT", 5432),
                        dbname=getattr(config, "POSTGRES_DB", "linkon"),
                        user=getattr(config, "POSTGRES_USER", "postgres"),
                        password=getattr(config, "POSTGRES_PASSWORD", "postgres"),
                        sslmode=getattr(config, "POSTGRES_SSLMODE", "prefer"),
                        cursor_factory=psycopg2.extras.RealDictCursor,
                    )
                logger.info(
                    "Initialized PostgreSQL ThreadedConnectionPool (min=1, max=20)"
                )
    return _connection_pool


class PageMetaSchema(Schema):
    page = fields.Integer(load_default=1, dump_default=1)
    per_page = fields.Integer(load_default=10, dump_default=10)
    total_elements = fields.Integer(load_default=0, dump_default=0)


def validate_identifier(name: str) -> str:
    """Validates that a SQL identifier contains only valid alphanumeric and underscore characters."""
    if not isinstance(name, str) or not re.fullmatch(r"^[a-zA-Z_][a-zA-Z0-9_]*$", name):
        raise ValueError(f"Invalid or unsafe SQL identifier: '{name}'")
    return name


def quote_identifier(name: str) -> str:
    """Validates and safely quotes a SQL identifier with double quotes."""
    valid_name = validate_identifier(name)
    escaped = valid_name.replace('"', '""')
    return f'"{escaped}"'


class PostgresRepository:
    """
    Data Access Object for PostgreSQL.
    Provides standard interface for CRUD operations with Marshmallow schemas,
    connection pooling, and transaction lifecycle management.
    """

    def __init__(
        self,
        table_name: str,
        schema: Optional[Type[Schema]] = None,
        conn: Optional[Any] = None,
        auto_commit: bool = True,
        db_url: Optional[str] = None,
        **kwargs,
    ):
        """
        Initializes the PostgresRepository.

        Args:
            table_name (str): Name of the table.
            schema (Type[Schema], optional): Marshmallow schema for serialization.
            conn: Existing psycopg2 connection. Defaults to None.
            auto_commit (bool): Whether to commit transactions automatically.
            db_url (str, optional): PostgreSQL connection URI / DSN.
        """
        self.raw_table_name = table_name
        self.table_name = quote_identifier(table_name)
        self.schema = schema() if schema else None
        self.pageSchema = None
        self._is_external_conn = conn is not None
        self._from_pool = False
        self.conn = conn
        self.auto_commit = auto_commit
        self.db_url = db_url or getattr(config, "DATABASE_URL", None)

        if schema:
            page_class = type(
                "pagination",
                (Schema,),
                {
                    "metadata": fields.Nested(PageMetaSchema, many=False),
                    "data": fields.Nested(schema, many=True),
                },
            )
            self.pageSchema = page_class()

        if not self.is_connected() and conn is None:
            self.connect()

    def connect(self) -> None:
        """Establishes or borrows a connection from the pool."""
        if not self.is_connected():
            try:
                try:
                    pool = get_connection_pool()
                    self.conn = pool.getconn()
                    self._from_pool = True
                except Exception as pool_err:
                    logger.warning(
                        f"Could not get connection from pool ({pool_err}), falling back to direct connection"
                    )
                    if self.db_url:
                        self.conn = psycopg2.connect(
                            self.db_url,
                            cursor_factory=psycopg2.extras.RealDictCursor,
                        )
                    else:
                        self.conn = psycopg2.connect(
                            host=getattr(config, "POSTGRES_HOST", "localhost"),
                            port=getattr(config, "POSTGRES_PORT", 5432),
                            dbname=getattr(config, "POSTGRES_DB", "linkon"),
                            user=getattr(config, "POSTGRES_USER", "postgres"),
                            password=getattr(config, "POSTGRES_PASSWORD", "postgres"),
                            sslmode=getattr(config, "POSTGRES_SSLMODE", "prefer"),
                            cursor_factory=psycopg2.extras.RealDictCursor,
                        )
                    self._from_pool = False

                self.conn.autocommit = self.auto_commit
                psycopg2.extras.register_default_jsonb(self.conn)
                logger.debug(f"Connected to PostgreSQL for table: {self.table_name}")
            except Exception as e:
                logger.error(f"Failed to connect to PostgreSQL: {e}")
                raise

    def is_connected(self) -> bool:
        """Checks if connection to PostgreSQL is established and active."""
        return self.conn is not None and not getattr(self.conn, "closed", False)

    def close(self) -> None:
        """Closes or returns connection to the pool."""
        if self.conn and not self._is_external_conn:
            conn = self.conn
            self.conn = None
            if getattr(self, "_from_pool", False):
                try:
                    pool = get_connection_pool()
                    if conn.closed:
                        pool.putconn(conn, close=True)
                    else:
                        if not conn.autocommit:
                            try:
                                conn.rollback()
                            except Exception:
                                pass
                        pool.putconn(conn)
                except Exception as e:
                    logger.debug(f"Error returning connection to pool: {e}")
                    try:
                        conn.close()
                    except Exception:
                        pass
            else:
                try:
                    conn.close()
                except Exception:
                    pass

    def __del__(self):
        """Destructor to ensure connection is returned/closed upon garbage collection."""
        try:
            self.close()
        except Exception:
            pass

    def __enter__(self):
        """Context manager entry point."""
        if not self.is_connected():
            self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit point with automatic commit / rollback and connection cleanup."""
        try:
            if self.conn and not self.conn.closed:
                if exc_type is not None:
                    try:
                        self.conn.rollback()
                    except Exception:
                        pass
                elif self.auto_commit and not self.conn.autocommit:
                    self.commit()
        finally:
            self.close()

    def commit(self):
        """Commits the current transaction."""
        if self.conn and not self.conn.closed and not self.conn.autocommit:
            try:
                self.conn.commit()
            except Exception as e:
                logger.debug(f"PostgresRepository commit exception: {e}")

    def rollback(self):
        """Rolls back the current transaction."""
        if self.conn and not self.conn.closed and not self.conn.autocommit:
            try:
                self.conn.rollback()
            except Exception as e:
                logger.debug(f"PostgresRepository rollback exception: {e}")

    def to_dict(self, row: Any) -> Any:
        """Post-processing hook for rows fetched from the database."""
        if not row:
            return row
        if isinstance(row, dict):
            result = {}
            for k, v in row.items():
                if isinstance(v, (str, bytes)):
                    if isinstance(v, str) and (v.startswith("{") or v.startswith("[")):
                        try:
                            result[k] = json.loads(v)
                            continue
                        except Exception:
                            pass
                result[k] = v
            return result
        return dict(row)

    def from_dict(self, vo: Dict[str, Any]) -> Dict[str, Any]:
        """Pre-processing hook for dictionaries before database operations."""
        if not vo:
            return vo
        res = {}
        for k, v in vo.items():
            if isinstance(v, (dict, list)):
                res[k] = psycopg2.extras.Json(v)
            else:
                res[k] = v
        return res

    def json_load(
        self, json_data: Any, many: bool = False, partial: bool = False
    ) -> Any:
        """Loads and validates JSON data using the assigned schema."""
        return (
            self.schema.load(json_data, many=many, partial=partial)
            if self.schema
            else json_data
        )

    def json_dump(self, row: Any, many: bool = False) -> Any:
        """Serializes an object using the assigned schema."""
        return self.schema.dump(row, many=many) if self.schema else row

    def _normalize_sql(self, sql: str) -> str:
        """Normalizes SQLite/DuckDB '?' parameter placeholders to PostgreSQL '%s'."""
        if "?" in sql:
            return sql.replace("?", "%s")
        return sql

    def _interpolate_sql(self, sql: str, params: Any) -> str:
        """Interpolates SQL with parameters for debugging purposes."""
        if not params:
            return sql
        try:
            return f"{sql} | PARAMS: {params}"
        except Exception as e:
            return f"{sql} | {e}"

    def _query(
        self, sql: str, params: Any = (), fetch: bool = False
    ) -> Optional[List[Dict[str, Any]]]:
        """Executes a SQL query on PostgreSQL."""
        if not self.is_connected():
            self.connect()

        norm_sql = self._normalize_sql(sql)
        logger.debug(self._interpolate_sql(norm_sql, params))

        cursor = self.conn.cursor()
        try:
            cursor.execute(norm_sql, params or None)
            if fetch:
                rows = cursor.fetchall()
                return [dict(r) for r in rows] if rows else []
            return None
        except Exception as e:
            self.rollback()
            raise e
        finally:
            cursor.close()

    def get_all(
        self,
        pagination: Optional[Dict[str, Any]] = None,
        order_by: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Retrieves all records with optional pagination and ordering."""
        count_sql = f"SELECT COUNT(*) AS total FROM {self.table_name}"
        total_rows = self._query(count_sql, fetch=True)
        total = total_rows[0]["total"] if total_rows else 0

        sql = f"SELECT * FROM {self.table_name}"
        if order_by:
            sql += f" ORDER BY {order_by}"

        params = []
        if pagination:
            page = pagination.get("page", 1)
            per_page = pagination.get("per_page", 10)
            offset = (page - 1) * per_page
            sql += " LIMIT %s OFFSET %s"
            params.extend([per_page, offset])
            pagination["total_elements"] = total
        else:
            pagination = {"total_elements": total, "page": 1, "per_page": total}

        rs = self._query(sql, params=tuple(params), fetch=True)
        rows = [self.to_dict(row) for row in (rs or [])]
        return {
            "metadata": pagination,
            "data": rows,
        }

    def get_desc_by_id(self, _id: Any) -> Optional[Dict[str, Any]]:
        """Retrieves id and name for a specific record."""
        sql = f"SELECT _id, name FROM {self.table_name} WHERE _id = %s"
        try:
            rs = self._query(sql, (_id,), fetch=True)
        except Exception:
            sql = f"SELECT id, name FROM {self.table_name} WHERE id = %s"
            rs = self._query(sql, (_id,), fetch=True)
        row = rs[0] if rs else None
        return self.to_dict(row) if row else None

    def get_by_id(self, _id: Any) -> Optional[Dict[str, Any]]:
        """Retrieves a complete record by its ID."""
        try:
            sql = f"SELECT * FROM {self.table_name} WHERE _id = %s"
            rs = self._query(sql, (_id,), fetch=True)
        except Exception:
            sql = f"SELECT * FROM {self.table_name} WHERE id = %s"
            rs = self._query(sql, (_id,), fetch=True)
        row = rs[0] if rs else None
        return self.to_dict(row) if row else None

    def get_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Retrieves a complete record by its name."""
        sql = f"SELECT * FROM {self.table_name} WHERE name = %s LIMIT 1"
        rs = self._query(sql, (name,), fetch=True)
        row = rs[0] if rs else None
        return self.to_dict(row) if row else None

    def update_by_id(self, _id: Any, vo: Dict[str, Any]) -> bool:
        """Updates a record by its ID."""
        vo_copy = dict(vo)
        vo_copy.pop("_id", None)
        vo_copy.pop("id", None)
        vo_processed = self.from_dict(vo_copy)
        if not vo_processed:
            return True

        keys = ", ".join([f"{quote_identifier(k)} = %s" for k in vo_processed.keys()])
        try:
            sql = f"UPDATE {self.table_name} SET {keys} WHERE _id = %s"
            values = list(vo_processed.values()) + [_id]
            self._query(sql, tuple(values))
        except Exception:
            sql = f"UPDATE {self.table_name} SET {keys} WHERE id = %s"
            values = list(vo_processed.values()) + [_id]
            self._query(sql, tuple(values))

        if self.auto_commit:
            self.commit()
        return True

    def persist(self, vo: Dict[str, Any], return_row: bool = False) -> Any:
        """Inserts a new record and returns the generated ID or full record dictionary."""
        vo_processed = self.from_dict(vo)
        keys = ", ".join([quote_identifier(k) for k in vo_processed.keys()])
        placeholders = ", ".join(["%s"] * len(vo_processed))

        cursor = self.conn.cursor()
        try:
            sql = f"INSERT INTO {self.table_name} ({keys}) VALUES ({placeholders}) RETURNING *"
            values = list(vo_processed.values())
            logger.debug(self._interpolate_sql(sql, values))
            cursor.execute(sql, values)
            row = cursor.fetchone()
            if self.auto_commit:
                self.commit()
            if row:
                row_dict = self.to_dict(dict(row))
                if return_row:
                    return row_dict
                return (
                    row_dict.get("_id")
                    or row_dict.get("id")
                    or list(row_dict.values())[0]
                )
            return None
        except Exception as e:
            self.rollback()
            raise e
        finally:
            cursor.close()

    def find_one(
        self, where_clause: str, params: Tuple = ()
    ) -> Optional[Dict[str, Any]]:
        """Finds a single record matching the where clause."""
        sql = f"SELECT * FROM {self.table_name} WHERE {where_clause} LIMIT 1"
        rows = self._query(sql, params, fetch=True)
        return self.to_dict(rows[0]) if rows else None

    def find_all(
        self,
        where_clause: Optional[str] = None,
        params: Tuple = (),
        order_by: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Finds all records matching the where clause with optional ordering and limit."""
        sql = f"SELECT * FROM {self.table_name}"
        if where_clause:
            sql += f" WHERE {where_clause}"
        if order_by:
            sql += f" ORDER BY {order_by}"
        if limit:
            sql += f" LIMIT {int(limit)}"
        rows = self._query(sql, params, fetch=True) or []
        return [self.to_dict(r) for r in rows]

    def delete(self, where_clause: str, params: Tuple = ()) -> bool:
        """Deletes records matching the where clause."""
        sql = f"DELETE FROM {self.table_name} WHERE {where_clause}"
        self._query(sql, params)
        if self.auto_commit:
            self.commit()
        return True

    def persist_many(self, arr: List[Dict[str, Any]]) -> Union[int, bool]:
        """Inserts multiple records in batch."""
        if not arr:
            return False

        first_vo = self.from_dict(arr[0])
        keys = ", ".join([quote_identifier(k) for k in first_vo.keys()])
        placeholders = ", ".join(["%s"] * len(first_vo))
        sql = f"INSERT INTO {self.table_name} ({keys}) VALUES ({placeholders})"

        values_list = [tuple(self.from_dict(vo).values()) for vo in arr]
        logger.debug(f"{sql} | {len(values_list)} records")

        cursor = self.conn.cursor()
        try:
            cursor.executemany(sql, values_list)
            if self.auto_commit:
                self.commit()
            return len(arr)
        except Exception as e:
            logger.error(f"Error in persist_many: {e}")
            try:
                self.conn.rollback()
            except Exception:
                pass
            return False
        finally:
            cursor.close()

    def delete_by_id(self, _id: Any) -> bool:
        """Deletes a record by its ID."""
        try:
            sql = f"DELETE FROM {self.table_name} WHERE _id = %s"
            self._query(sql, (_id,))
        except Exception:
            sql = f"DELETE FROM {self.table_name} WHERE id = %s"
            self._query(sql, (_id,))

        if self.auto_commit:
            self.commit()
        return True

    def delete_all(self) -> bool:
        """Deletes all records from the table."""
        sql = f"DELETE FROM {self.table_name}"
        self._query(sql)
        if self.auto_commit:
            self.commit()
        return True

    def ddl(self, sql: str) -> None:
        """
        Executes a DDL statement, adapting SQLite/DuckDB constructs (like AUTOINCREMENT, datetime('now'))
        to native PostgreSQL syntax.
        """
        adapted_sql = sql
        adapted_sql = re.sub(
            r"INTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT",
            "SERIAL PRIMARY KEY",
            adapted_sql,
            flags=re.IGNORECASE,
        )
        adapted_sql = re.sub(
            r"datetime\('now'\)",
            "NOW()",
            adapted_sql,
            flags=re.IGNORECASE,
        )
        logger.debug(f"Executing DDL: {adapted_sql}")
        cursor = self.conn.cursor()
        try:
            cursor.execute(adapted_sql)
            if self.auto_commit:
                self.commit()
        except Exception as e:
            self.rollback()
            raise e
        finally:
            cursor.close()

    def count_all(
        self, where_clause: Optional[str] = None, params: Optional[Tuple] = None
    ) -> int:
        """Count all records in the table with optional where clause."""
        sql = f"SELECT COUNT(*) AS total FROM {self.table_name}"
        if where_clause:
            sql += f" WHERE {where_clause}"
        result = self._query(sql, params or (), fetch=True)
        return result[0]["total"] if result else 0


__all__ = [
    "PostgresRepository",
    "PageMetaSchema",
    "validate_identifier",
    "quote_identifier",
]

---
name: duckdb-repository
description: Use when creating or modifying Linkon Marshmallow models, DuckDB repositories, or database schema registrations.
---

# Create or Update a DuckDB Model & Repository

1. Read `.agents/rules/backend-architecture.md` and inspect an existing pair such as
   `api/model/space_model.py` + `api/repository/space_repository.py` or
   `api/model/session_model.py` + `api/repository/session_repository.py`.
2. Define the Marshmallow `Schema` in `api/model/<entity>_model.py` with
   `class Meta: unknown = EXCLUDE`, keeping it free of SQL or I/O.
3. Implement `<Entity>Repository(DuckDAO)` in
   `api/repository/<entity>_repository.py`:
   - Pass `db_path=config.DB_PATH`, `table_name`, `schema`, `auto_commit`, and `conn` to `super().__init__`.
   - Implement `create_schema()` using DuckDB DDL (`CREATE TABLE IF NOT EXISTS ...`).
   - Normalize `id` <-> `_id` in `from_dict` / `to_dict`, and use `?` parameterized queries.
   - Reuse `DuckDAO` helpers (`persist`, `get_by_id`, `get_all`, `find_one`,
     `find_all`, `update_by_id`, `delete`, `delete_by_id`, `count_all`).
   - Declare all imports at module scope.
4. Register `with <Entity>Repository() as dao: dao.create_schema()` in
   `api/tasks.py` (`install()`).
5. Validate syntax with `python3 -m py_compile` on all changed files and run any
   available checks.

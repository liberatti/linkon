from datetime import datetime, timedelta
import os
import socket
import time
import traceback

from middleware.logging_manager import logger

import config


def install():
    """Initializes LinkON database schema."""
    logger.info("Installing LinkON")
    os.makedirs(config.DB_PATH, exist_ok=True)
    db_file = os.path.join(config.DB_PATH, "app.duckdb")
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception as e:
            logger.warning(f"Failed to remove existing database file {db_file}: {e}")

    try:
        from api.repository.project_repository import ProjectRepository

        with ProjectRepository() as dao:
            dao.create_schema()
    except Exception as e:
        logger.error(f"Failed to create schema during install: {e}")

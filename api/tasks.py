from datetime import datetime, timedelta
import os
import socket
import time
import traceback

from middleware.logging_manager import logger

from api.repository.project_repository import (
    ProjectRepository,
    ProjectMembershipRepository,
)
from api.repository.user_repository import UserRepository
import config


def install():
    """Initializes LinkON database schema."""
    logger.info("Installing LinkON")
    with ProjectRepository() as dao:
        dao.create_schema()
    with ProjectMembershipRepository() as dao:
        dao.create_schema()
    with UserRepository() as dao:
        dao.create_schema()

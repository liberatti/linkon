from datetime import datetime, timedelta
import os
import socket
import time
import traceback

from middleware.logging_manager import logger

from api.repository.space_repository import (
    SpaceRepository,
    SpaceMembershipRepository,
)
from api.repository.user_repository import UserRepository
import config


def install():
    """Initializes LinkON database schema."""
    logger.info("Installing LinkON")
    with SpaceRepository() as dao:
        dao.create_schema()
    with SpaceMembershipRepository() as dao:
        dao.create_schema()
    with UserRepository() as dao:
        dao.create_schema()

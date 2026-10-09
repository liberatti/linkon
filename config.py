"""Global configuration variables and environment settings for Linkon."""

import json
import os
import re
import secrets
import socket

from typing import Any

import pytz

APP_BASE = os.environ.get("APP_BASE", ".")
APP_CONTEXT = os.getenv("APP_CONTEXT", "/linkon")
try:
    APP_VERSION = json.load(open(os.path.join(APP_BASE, "package.json")))["version"]
except Exception:
    APP_VERSION = "develop"

DATETIME_FMT = "%Y-%m-%dT%H:%M:%S.%fZ"
TZ = pytz.timezone("UTC")

BASE_PATH = "/app"
DB_PATH = os.environ.get("DATA_PATH", os.environ.get("DB_PATH", "/app/data"))

# Database Config
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "db")
POSTGRES_PORT = int(os.environ.get("POSTGRES_PORT", 5432))
POSTGRES_DB = os.environ.get("POSTGRES_DB", "linkon")
POSTGRES_USER = os.environ.get("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "postgres")
POSTGRES_SSLMODE = os.environ.get("POSTGRES_SSLMODE", "prefer")
DATABASE_URL = os.environ.get("DATABASE_URL")

LOGLEVEL = os.environ.get("LOGLEVEL", "INFO").upper()

# Security & JWT Config
SECURITY_ENABLED = bool(os.environ.get("SECURITY_ENABLED", "true"))
JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", secrets.token_urlsafe(32))
JWT_EXPIRE = int(os.environ.get("JWT_EXPIRE", "3600"))
JWT_EXPIRE_SECONDS = int(os.environ.get("JWT_EXPIRE_SECONDS", str(JWT_EXPIRE)))
JWT_AUD = os.environ.get("JWT_AUD", "linkon")

# Keycloak / OIDC Config
KC_URL = os.environ.get("KC_URL", "http://oidc:8080")
KC_PUBLIC_URL = os.environ.get("KC_PUBLIC_URL", "http://localhost:9000")
KC_REALM = os.environ.get("KC_REALM", "master")
KC_CLIENT_ID = os.environ.get("KC_CLIENT_ID", "linkon-api")
KC_SECRET_KEY = os.environ.get("KC_SECRET", "")
KC_ADMIN_USERNAME = os.environ.get("KC_ADMIN_USERNAME", "admin")
KC_ADMIN_PASSWORD = os.environ.get(
    "KC_ADMIN_PASSWORD",
    os.environ.get("KC_BOOTSTRAP_ADMIN_PASSWORD", "admin"),
)
KC_SSL_VERIFY = os.environ.get("KC_SSL_VERIFY", "false").lower() in ("true", "1", "yes")

CORS = {
    r"/*": {
        "origins": "*",
        "methods": ["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        "allow_headers": [
            "Content-Type",
            "Authorization",
            "X-Requested-With",
            "Account-ID",
            "Refresh-Token",
            "pragma",
        ],
        "expose_headers": [
            "Content-Type",
            "Authorization",
            "X-Total-Count",
            "X-Page",
            "X-Size",
        ],
        "supports_credentials": True,
        "max_age": 3600,
    }
}


def get(key: str, default: Any = None) -> Any:
    """Helper to access config attributes by key with default value."""
    return globals().get(key, default)

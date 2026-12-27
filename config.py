"""Global configuration variables and environment settings for Linkon."""

import json
import os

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

LOGLEVEL = os.environ.get("LOGLEVEL", "INFO").upper()
WG_MODE = os.environ.get("WG_MODE", "native").strip().lower()
if WG_MODE not in ("native", "virtual"):
    WG_MODE = "native"

# JWT Auth Config
JWT_SECRET_KEY = os.environ.get(
    "JWT_SECRET_KEY", "linkon-dev-secret-change-in-production"
)
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
JWT_AUD = os.environ.get("JWT_AUD", "linkon")
JWT_EXPIRE = int(os.environ.get("JWT_EXPIRE", 3600))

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

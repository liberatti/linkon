from typing import Any, Optional

try:
    from flask import Flask
    from flask_socketio import SocketIO
except Exception:
    Flask = None
    SocketIO = None


class SocketIOManager:
    """Manages SocketIO instance if available."""

    def __init__(self, app: Optional[Any] = None):
        self.socketio = None
        if app is not None and SocketIO is not None:
            self.socketio = SocketIO(app, async_mode="gevent", cors_allowed_origins="*")


def init_socketio(app: Optional[Any] = None):
    """Initializes and returns a SocketIO instance for the Flask application if available."""
    if SocketIO is None:
        return None
    return SocketIOManager(app).socketio

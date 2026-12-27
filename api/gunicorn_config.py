"""Gunicorn configuration file managing process lifecycle hooks and background schedulers."""

try:
    import gevent.monkey

    gevent.monkey.patch_all()
except ImportError:
    pass

import os
import threading
import time
import traceback
import schedule
from middleware.logging_manager import logger, LoggingManager

import config as _config

from api.tasks import (
    install,
    start_server,
    sync_peer_status,
)

LoggingManager(loglevel=_config.LOGLEVEL)

stop_event = threading.Event()


def _scheduler():
    """Runs scheduled background jobs until stop_event is signaled."""
    while not stop_event.is_set():
        try:
            schedule.run_pending()
        except Exception as ex:
            traceback.print_exception(ex)
            logger.error(f"Error running scheduled task: {ex}")
        time.sleep(1)


def on_starting(server):
    """Gunicorn master process initialization hook."""
    if not os.environ.get("JWT_SECRET_KEY"):
        os.environ["JWT_SECRET_KEY"] = _config.JWT_SECRET_KEY


def post_fork(server, worker):
    """Gunicorn post-fork hook initializing instance roles, tasks, and background threads."""
    db_file = os.path.join(_config.DB_PATH, "app.duckdb")
    if os.path.exists(db_file):
        start_server()
    else:
        install()
    schedule.every(15).seconds.do(sync_peer_status)
    threading.Thread(target=_scheduler, daemon=True).start()


def on_reload(server):
    """Gunicorn hook executed on server reload to stop background threads."""
    stop_event.set()


def on_exit(server):
    """Gunicorn hook executed on server shutdown."""
    stop_event.set()


workers = 1
worker_class = "gevent"
async_mode = "gevent"
preload_app = False
bind = "0.0.0.0:5000"
scheduler_started = False
accesslog = "-"
errorlog = "-"
loglevel = _config.LOGLEVEL

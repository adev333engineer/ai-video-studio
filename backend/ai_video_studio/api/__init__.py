"""FastAPI REST + WebSocket backend for AI Video Studio."""

from .server import app, create_app, run_server

__all__ = ["app", "create_app", "run_server"]

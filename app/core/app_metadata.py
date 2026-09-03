"""Bridge between runtime application metadata and the FastAPI instance.

Kept in its own module so both ``app/application.py`` (lifespan) and the
system-settings route can import it without circular-import issues.
"""

from __future__ import annotations

from fastapi import FastAPI

from app.schemas.runtime_config import ApplicationRuntimeSettings


def apply_runtime_app_metadata(app: FastAPI, application: ApplicationRuntimeSettings) -> None:
    """Write runtime application metadata onto the FastAPI instance."""
    app.title = application.app_title
    app.description = application.app_description
    app.openapi_schema = None

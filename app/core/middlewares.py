"""HTTP middlewares: background tasks, DB context, and audit logging.

``HttpAuditLogMiddleware`` holds only configuration and dispatch; the capture
and serialization logic lives in ``app.core.audit_capture``.
"""

from __future__ import annotations

import re
from datetime import datetime

from fastapi.responses import Response
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core import audit_capture
from .bgtask import BgTasks


class SimpleBaseMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive=receive)

        response = await self.before_request(request) or self.app
        await response(request.scope, request.receive, send)
        await self.after_request(request)

    async def before_request(self, request: Request):
        return self.app

    async def after_request(self, request: Request):
        return None


class BackGroundTaskMiddleware(SimpleBaseMiddleware):
    async def before_request(self, request):
        await BgTasks.init_bg_tasks_obj()

    async def after_request(self, request):
        await BgTasks.execute_tasks()


class DatabaseContextMiddleware(BaseHTTPMiddleware):
    """Ensure requests run after the database runtime has been initialized."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        db_runtime = getattr(request.app.state, "db_runtime", None)
        if db_runtime is None:
            return await call_next(request)

        async with db_runtime.activate():
            return await call_next(request)


class HttpAuditLogMiddleware(BaseHTTPMiddleware):
    """Audit-log middleware: configuration + request dispatch."""

    def __init__(self, app, methods: list[str], exclude_paths: list[str]):
        super().__init__(app)
        self.methods = methods
        self.exclude_paths = exclude_paths
        # Compile regular expressions up front for better performance.
        self.exclude_paths_regex = [re.compile(path, re.I) for path in exclude_paths]

    async def before_request(self, request: Request):
        """Handle request preprocessing."""
        if audit_capture.should_skip(request, self.methods, self.exclude_paths_regex):
            request.state.skip_audit_log = True
            return

        request.state.request_args = await audit_capture.collect_request_args(request)

    async def after_request(self, request: Request, response: Response, process_time: int):
        """Handle post-response processing."""
        if getattr(request.state, "skip_audit_log", False):
            return response

        data = await audit_capture.build_request_log(request=request, response=response)
        data["response_time"] = process_time

        request_args = getattr(request.state, "request_args", {}) or {}
        data["request_args"] = audit_capture.redact_sensitive_data(audit_capture.safe_serialize(request_args))

        response_body = await audit_capture.extract_response_body(response)
        data["response_body"] = audit_capture.redact_sensitive_data(audit_capture.safe_serialize(response_body))

        # Defer the database write to a background task. The repository is
        # resolved per request from app.state so the middleware keeps no
        # container coupling of its own.
        repository = request.app.state.container.audit_log_repository()
        await BgTasks.add_task(repository.create, data)

        return response

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        """Handle request dispatch."""
        start_time = datetime.now()
        await self.before_request(request)
        response = await call_next(request)
        end_time = datetime.now()
        process_time = int((end_time.timestamp() - start_time.timestamp()) * 1000)
        await self.after_request(request, response, process_time)
        return response

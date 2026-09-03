"""Pure capture/serialization logic for HTTP audit logging.

Extracted from ``HttpAuditLogMiddleware`` so the middleware keeps only
configuration and dispatch; these functions are stateless and independently
testable.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import FastAPI
from fastapi.responses import Response
from fastapi.routing import APIRoute
from starlette.requests import Request

from app.repositories.api_repository import ApiRepository

SENSITIVE_KEYS = {
    "password",
    "old_password",
    "new_password",
    "confirm_password",
    "access_token",
    "refresh_token",
    "token",
    "authorization",
    "secret_key",
}

# Response bodies above this size are not captured.
MAX_BODY_SIZE = 1024 * 1024  # 1 MB


def redact_sensitive_data(value: Any) -> Any:
    """Recursively replace sensitive values with a placeholder."""
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in SENSITIVE_KEYS:
                redacted[key] = "***REDACTED***"
            else:
                redacted[key] = redact_sensitive_data(item)
        return redacted

    if isinstance(value, list):
        return [redact_sensitive_data(item) for item in value]

    return value


def safe_serialize(obj: Any) -> Any:
    """
    Safely serialize an object so complex values can be converted to JSON.

    Args:
        obj: Object to serialize.

    Returns:
        A JSON-safe representation of the object.
    """
    if obj is None:
        return None

    if isinstance(obj, (str, int, float, bool)):
        return obj

    if isinstance(obj, list):
        return [safe_serialize(item) for item in obj]

    if isinstance(obj, dict):
        return {k: safe_serialize(v) for k, v in obj.items()}

    try:
        if hasattr(obj, "__dict__"):
            return {"_type": obj.__class__.__name__, **safe_serialize(obj.__dict__)}

        return str(obj)
    except Exception:
        return f"<Non-serializable object: {obj.__class__.__name__}>"


async def collect_request_args(request: Request) -> dict:
    """Return request arguments with optimized parsing logic."""
    args = {}

    try:
        # Collect query parameters.
        for key, value in request.query_params.items():
            args[key] = value

        # Collect the request body.
        if request.method in ["POST", "PUT", "PATCH"]:
            try:
                body_bytes = await request.body()
                if not body_bytes:
                    return args

                content_type = request.headers.get("content-type", "").lower()

                if "application/json" in content_type:
                    body_str = body_bytes.decode("utf-8", errors="replace")
                    try:
                        body = json.loads(body_str)
                        if isinstance(body, dict):
                            for k, v in body.items():
                                if hasattr(v, "filename"):  # File upload payload.
                                    args[k] = v.filename
                                elif isinstance(v, list) and v and hasattr(v[0], "filename"):
                                    args[k] = [file.filename for file in v]
                                else:
                                    args[k] = v
                        else:
                            args["body"] = body
                    except json.JSONDecodeError:
                        args["raw_body"] = body_str[:1000]
                elif "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
                    try:
                        # For file uploads, record only file metadata instead of the whole file object.
                        form = await request.form()
                        for k, v in form.items():
                            if hasattr(v, "filename") and hasattr(v, "size"):
                                args[k] = {
                                    "filename": getattr(v, "filename", "unknown"),
                                    "content_type": getattr(v, "content_type", "unknown"),
                                    "size": getattr(v, "size", 0),
                                }
                            else:
                                args[k] = str(v)
                    except Exception as e:
                        args["form_parse_error"] = str(e)[:200]
                else:
                    # For other content types, keep only a limited raw preview.
                    args["raw_body"] = body_bytes.decode("utf-8", errors="replace")[:1000]
            except Exception as e:
                args["parse_error"] = str(e)[:200]
    except Exception as e:
        args["middleware_error"] = str(e)[:200]

    return args


async def lenient_json(v: Any) -> Any:
    """Parse JSON leniently while reducing unnecessary async overhead."""
    if v is None:
        return {}

    if isinstance(v, bytes):
        try:
            v = v.decode("utf-8", errors="replace")
        except Exception:
            return {"raw_content": "Binary content"}

    if isinstance(v, str):
        if not v or v.isspace():
            return {}

        try:
            # Parse small strings inline without extra async overhead.
            if len(v) < 10000:
                return json.loads(v)

            # Parse large strings in a worker thread.
            import asyncio

            return await asyncio.to_thread(json.loads, v)
        except (ValueError, TypeError, json.JSONDecodeError):
            preview = str(v)[:100] + ("..." if len(str(v)) > 100 else "")
            return {"raw_content": preview}

    return v


async def extract_response_body(response: Response) -> Any:
    """Return the response body while handling large payloads efficiently."""
    content_length = response.headers.get("content-length")
    if content_length and int(content_length) > MAX_BODY_SIZE:
        return {"truncated": True, "message": "Response too large to log"}

    content_type = (response.headers.get("content-type") or "").lower()
    if content_type.startswith(("image/", "audio/", "video/", "font/")):
        return {"truncated": True, "message": f"Binary response skipped: {content_type}"}
    if any(
        marker in content_type
        for marker in (
            "application/octet-stream",
            "application/pdf",
            "application/zip",
            "application/vnd",
            "multipart/",
        )
    ):
        return {"truncated": True, "message": f"Binary response skipped: {content_type}"}

    try:
        if hasattr(response, "body"):
            body = response.body
        else:
            return {"truncated": True, "message": "Streaming response skipped"}

        if isinstance(body, bytes) and len(body) > MAX_BODY_SIZE:
            return {"truncated": True, "message": "Response too large to log"}

        return await lenient_json(body)
    except Exception as e:
        return {"error": f"Response parsing error: {str(e)[:200]}"}


async def build_request_log(request: Request, response: Response) -> dict:
    """Build audit-log data from the request and response with optimized route matching."""
    data = {
        "path": request.url.path,
        "status": response.status_code,
        "method": request.method,
        "module": "",
        "summary": "",
        "user_id": 0,
        "username": "",
        "ip_address": request.client.host if request.client else "",
        "user_agent": request.headers.get("user-agent", ""),
    }

    operation_map = {"GET": "查询", "POST": "创建", "PUT": "更新", "DELETE": "删除"}
    data["operation_type"] = operation_map.get(request.method, "其他")

    if 200 <= response.status_code < 300:
        data["log_level"] = "info"
    elif 300 <= response.status_code < 400:
        data["log_level"] = "warning"
    else:
        data["log_level"] = "error"

    # Resolve route metadata.
    app: FastAPI = request.app
    for route in app.routes:
        if (
            isinstance(route, APIRoute)
            and route.path_regex.match(request.url.path)
            and request.method in route.methods
        ):
            data["module"] = ",".join(route.tags)
            data["summary"] = ApiRepository.require_route_summary(route)
            break

    user_obj = getattr(request.state, "current_user", None)
    if user_obj:
        data["user_id"] = user_obj.id
        data["username"] = user_obj.username

    return data


def should_skip(request: Request, methods: list[str], exclude_paths_regex: list) -> bool:
    """Return whether audit logging should be skipped for the request."""
    if request.method not in methods:
        return True

    path = request.url.path
    for pattern in exclude_paths_regex:
        if pattern.search(path):
            return True

    return False

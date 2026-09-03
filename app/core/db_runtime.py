"""Tortoise database runtime.

The lifecycle (init/shutdown) is container-managed via the
``init_database_runtime`` resource factory. The ``DatabaseRuntime`` class
itself is only a runtime view: ``initialized`` reflects the process-global
Tortoise state and ``activate()`` provides the per-request guard used by
``DatabaseContextMiddleware``.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from tortoise import Tortoise, connections

from app.settings import settings


class DatabaseRuntime:
    """
    Per-container view over the process-global Tortoise lifecycle.

    Note: ``Tortoise._inited`` is process-global; the container resource
    manages it on behalf of the single container alive in this process
    (server runtime or one CLI command).
    """

    @property
    def initialized(self) -> bool:
        return bool(getattr(Tortoise, "_inited", False))

    def ensure_initialized(self) -> None:
        if not self.initialized:
            raise RuntimeError("数据库运行时尚未初始化")

    @asynccontextmanager
    async def activate(self) -> AsyncIterator[None]:
        self.ensure_initialized()
        yield


@asynccontextmanager
async def init_database_runtime() -> AsyncIterator[DatabaseRuntime]:
    """Container-managed Tortoise lifecycle (Resource factory).

    Initializes Tortoise on enter and closes all connections on exit; a
    failed init cleans up the half-initialized state before re-raising.
    """
    try:
        await Tortoise.init(config=settings.tortoise_orm)
    except Exception:
        await connections.close_all(discard=True)
        Tortoise._inited = False
        raise

    yield DatabaseRuntime()

    await connections.close_all(discard=True)
    Tortoise._inited = False

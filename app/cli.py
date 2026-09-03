"""Project operations entrypoint and command dispatcher.

``serve`` starts the ASGI server (Grianian target ``app.asgi:app``); the
database/bootstrap commands delegate to ``app.bootstrap.operations``. This
module stays a pure dispatcher: no container or database handling here.
"""

from __future__ import annotations

import argparse
import asyncio
import platform
from collections.abc import Sequence

from granian import Granian

from app.bootstrap.operations import (
    bootstrap_application_data,
    run_with_database_context,
    seed_application_data,
    sync_api_metadata,
)
from app.bootstrap.seeding import bootstrap_database
from app.settings import settings
from app.settings.reload_config import RELOAD_CONFIG
from app.utils.log_control import init_logging, logger


def serve() -> None:
    server_options = build_server_options()
    Granian(
        "app.asgi:app",
        interface="asgi",
        address=settings.HOST,
        port=settings.PORT,
        reload=settings.server_reload_enabled,
        **server_options,
        **RELOAD_CONFIG,
    ).serve()


def build_server_options() -> dict[str, int]:
    current_platform = platform.system().lower()

    if current_platform == "windows":
        return {"workers": 1}

    if current_platform == "linux":
        return {
            "workers": 8,
            "runtime_threads": 10,
            "runtime_blocking_threads": 4,
            "blocking_threads": 1,
        }

    return {}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Project operations entrypoint")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("serve", help="Start the ASGI service")

    db_parser = subparsers.add_parser("db", help="Database and metadata operations")
    db_subparsers = db_parser.add_subparsers(dest="db_command", required=True)
    db_subparsers.add_parser("upgrade", help="Apply committed database migrations")
    db_subparsers.add_parser("seed", help="Seed default roles, admin user, and baseline permissions")
    db_subparsers.add_parser("sync", help="Sync API catalog from declared application routes")

    subparsers.add_parser("bootstrap", help="Apply migrations, seed baseline data, and refresh API catalog")
    return parser


async def execute_async_command(args: argparse.Namespace) -> int:
    init_logging()
    command_label = args.command if args.command != "db" else f"db {args.db_command}"

    try:
        if args.command == "db" and args.db_command == "upgrade":
            await bootstrap_database()
        elif args.command == "db" and args.db_command == "seed":
            await run_with_database_context(seed_application_data)
        elif args.command == "db" and args.db_command == "sync":
            await run_with_database_context(sync_api_metadata)
        elif args.command == "bootstrap":
            await bootstrap_database()
            await run_with_database_context(bootstrap_application_data)
        else:
            raise ValueError(f"Unsupported command: {command_label}")
    except Exception:
        logger.exception(f"Operations command failed: {command_label}")
        return 1

    logger.info(f"Operations command completed: {command_label}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "serve":
        serve()
        return 0

    return asyncio.run(execute_async_command(args))


__all__ = ["build_parser", "main", "serve"]

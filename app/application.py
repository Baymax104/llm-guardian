import asyncio
from contextlib import asynccontextmanager
import mimetypes
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.app_metadata import apply_runtime_app_metadata
from app.core.container import Container
from app.core.db_runtime import DatabaseRuntime
from app.core.init_app import make_middlewares, register_exceptions, register_routers
from app.repositories.api_repository import ApiRepository
from app.settings import settings
from app.utils.log_control import init_logging, log_manager, logger


mimetypes.add_type("image/webp", ".webp")


class SPAStaticFiles(StaticFiles):
    """StaticFiles variant that falls back to index.html for SPA routes."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code != 404:
                raise
            if "." in Path(path).name:
                raise
            return await super().get_response("index.html", scope)


def get_frontend_dist_path() -> Path:
    """Return the built frontend distribution path."""
    return settings.BASE_DIR / "web" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    init_logging()
    logger.info(f"Starting application in environment: {settings.APP_ENV}")
    app.state.db_runtime = DatabaseRuntime()

    try:
        await app.state.db_runtime.initialize()
        async with app.state.db_runtime.activate():
            system_setting_service = app.state.container.system_setting_service()
            logging_changed = await system_setting_service.load_runtime_config()
            if logging_changed:
                log_manager.setup_logger(system_setting_service.runtime_config.logging, force=True)
            apply_runtime_app_metadata(app, system_setting_service.get_app_metadata())
            logger.info("Runtime configuration loaded from database")
        logger.info("Application startup completed")
    except Exception as exc:
        logger.error(f"Application startup failed: {exc}")
        raise

    try:
        yield
    except asyncio.CancelledError:
        logger.warning("Application execution was cancelled; shutting down...")
    finally:
        logger.info("Shutting down application...")
        db_runtime = getattr(app.state, "db_runtime", None)
        if db_runtime is not None:
            try:
                await asyncio.shield(db_runtime.close())
            except Exception:
                pass


def create_app() -> FastAPI:
    frontend_dist_path = get_frontend_dist_path()
    frontend_index_path = frontend_dist_path / "index.html"

    # Per-runtime container: created here (never at import time) and exposed
    # on app.state so lifespan/middlewares/Depends resolvers share it.
    container = Container()

    # FastAPI metadata starts from factory defaults; the lifespan overwrites
    # it with DB-loaded runtime values via apply_app_metadata.
    default_application = container.runtime_config().application
    app = FastAPI(
        title=default_application.app_title,
        description=default_application.app_description,
        version=settings.VERSION,
        openapi_url="/openapi.json",
        swagger_ui_parameters={"persistAuthorization": True},
        middleware=make_middlewares(),
        lifespan=lifespan,
        redirect_slashes=False,
    )
    app.state.container = container
    register_exceptions(app)
    register_routers(app, prefix="/api")

    # Single wiring point: resolves Provide[...] markers in route module
    # endpoint signatures (module list declared in Container.wiring_config).
    container.wire()

    app.mount("/static", StaticFiles(directory=settings.storage_root_path, check_dir=False), name="static")

    @app.get("/health", summary="健康检查")
    async def health():
        return {
            "status": "ok",
            "app": app.state.container.runtime_config().application.project_name,
            "version": settings.VERSION,
            "environment": settings.APP_ENV,
        }

    if settings.is_production and frontend_index_path.exists():
        logger.info(f"Frontend bundle detected at: {frontend_dist_path}")
        app.mount("/", SPAStaticFiles(directory=frontend_dist_path, html=True), name="frontend")
    else:
        logger.info(
            f"Frontend bundle unavailable for runtime mode; root will redirect to /docs "
            f"(env={settings.APP_ENV}, path={frontend_dist_path})"
        )

        @app.get("/", summary="根路径重定向")
        async def root():
            return RedirectResponse(url="/docs")

    ApiRepository.validate_route_summaries(app.routes)
    return app

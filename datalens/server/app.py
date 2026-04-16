"""FastAPI application factory."""

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from datalens.config import settings
from datalens.engine.dataset_manager import (
    DatasetManager,
    DatasetNotFoundError,
    DatasetTooLargeError,
)
from datalens.server.middleware.security import (
    LocalhostOnlyMiddleware,
    RateLimitMiddleware,
    RequestSizeLimitMiddleware,
)
from datalens.server.dependencies import get_manager
from datalens.server.models.responses import ApiResponse
from datalens.server.routes import analysis, cleaning, preview, query, upload

logger = logging.getLogger(__name__)


def create_app(tables_dir=None) -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        docs_url="/api/docs",
        redoc_url=None,
    )

    # Initialize DatasetManager and wire it as a dependency override
    manager = DatasetManager(tables_dir=tables_dir)
    app.dependency_overrides[get_manager] = lambda: manager

    # --- Middleware (last added = first executed) ---
    app.add_middleware(RequestSizeLimitMiddleware)
    app.add_middleware(LocalhostOnlyMiddleware)
    app.add_middleware(RateLimitMiddleware)

    # --- Exception handlers ---
    @app.exception_handler(DatasetNotFoundError)
    async def dataset_not_found_handler(request: Request, exc: DatasetNotFoundError):
        return JSONResponse(
            status_code=404,
            content=ApiResponse(success=False, error=str(exc)).model_dump(),
        )

    @app.exception_handler(DatasetTooLargeError)
    async def dataset_too_large_handler(request: Request, exc: DatasetTooLargeError):
        return JSONResponse(
            status_code=413,
            content=ApiResponse(success=False, error=str(exc)).model_dump(),
        )

    @app.exception_handler(KeyError)
    async def key_error_handler(request: Request, exc: KeyError):
        return JSONResponse(
            status_code=422,
            content=ApiResponse(success=False, error=str(exc)).model_dump(),
        )

    @app.exception_handler(ValueError)
    async def value_error_handler(request: Request, exc: ValueError):
        return JSONResponse(
            status_code=422,
            content=ApiResponse(success=False, error=str(exc)).model_dump(),
        )

    @app.exception_handler(Exception)
    async def catch_all_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=500,
            content=ApiResponse(success=False, error="Errore interno del server").model_dump(),
        )

    # --- Routers ---
    app.include_router(upload.router, prefix="/api/datasets", tags=["datasets"])
    app.include_router(preview.router, prefix="/api/datasets", tags=["preview"])
    app.include_router(analysis.router, prefix="/api/datasets", tags=["analysis"])
    app.include_router(query.router, prefix="/api/datasets", tags=["query"])
    app.include_router(cleaning.router, prefix="/api/datasets", tags=["cleaning"])

    # --- Static files (MUST be last — catch-all for SPA) ---
    static_dir = settings.static_dir
    if static_dir.is_dir():
        app.mount("/", StaticFiles(directory=str(static_dir), html=True), name="static")
    else:
        logger.warning("Static files directory not found: %s", static_dir)

    return app

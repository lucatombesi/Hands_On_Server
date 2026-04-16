"""Entry point: start Uvicorn server and open browser."""

import logging
import os
import sys
import webbrowser
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI

from datalens.config import settings

# Enable ANSI colors on Windows
if sys.platform == "win32":
    os.system("")


def _configure_logging() -> None:
    """Configure colored structured logging."""
    log_format = (
        "\033[90m%(asctime)s\033[0m "
        "\033[1m%(levelname)-8s\033[0m "
        "\033[36m%(name)s\033[0m "
        "%(message)s"
    )
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format=log_format,
        datefmt="%H:%M:%S",
    )


def main() -> None:
    """Start the DataLens server."""
    _configure_logging()
    logger = logging.getLogger("datalens")

    url = f"http://{settings.host}:{settings.port}"

    logger.info("=" * 50)
    logger.info("  %s v%s", settings.app_name, settings.version)
    logger.info("  Server: %s", url)
    logger.info("  API docs: %s/api/docs", url)
    logger.info("  Tables dir: %s", settings.tables_dir)
    logger.info("=" * 50)

    if settings.auto_open_browser:
        import threading
        threading.Timer(1.5, webbrowser.open, args=[url]).start()

    try:
        uvicorn.run(
            "datalens.server.app:create_app",
            factory=True,
            host=settings.host,
            port=settings.port,
            log_level=settings.log_level.lower(),
        )
    except OSError as e:
        if "address already in use" in str(e).lower() or "10048" in str(e):
            logger.error(
                "Porta %d già in uso. Prova a impostare DATALENS_PORT=<altra_porta>",
                settings.port,
            )
        else:
            raise


if __name__ == "__main__":
    main()

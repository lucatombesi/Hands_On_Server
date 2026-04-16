"""Application configuration with environment variable overrides."""

import shutil
import sys
from pathlib import Path

from pydantic_settings import BaseSettings


def _get_static_dir() -> Path:
    """Static files always come from the bundled _MEIPASS (or the source tree)."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "datalens" / "frontend" / "static"  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent / "frontend" / "static"


def _get_tables_dir() -> Path:
    """Tables directory lives next to the exe (frozen) or in the source tree (dev).

    On first run as a frozen exe the bundled default CSVs are copied here
    so the user has working sample data out of the box.
    """
    if getattr(sys, "frozen", False):
        # Folder next to DataLens-Server.exe — writable, persistent
        exe_dir    = Path(sys.executable).resolve().parent
        tables_dir = exe_dir / "tables"
        tables_dir.mkdir(parents=True, exist_ok=True)

        # Seed default CSVs from the bundle if not present yet
        bundled = Path(sys._MEIPASS) / "datalens" / "tables"  # type: ignore[attr-defined]
        if bundled.is_dir():
            for csv in bundled.glob("*.csv"):
                dest = tables_dir / csv.name
                if not dest.exists():
                    shutil.copy2(csv, dest)

        return tables_dir

    # Dev: use the source tables/ folder as usual
    return Path(__file__).resolve().parent / "tables"


class Settings(BaseSettings):
    """DataLens configuration. All values can be overridden via DATALENS_ env vars."""

    app_name: str = "DataLens"
    version: str = "0.1.0"
    host: str = "127.0.0.1"
    port: int = 8550
    max_upload_bytes: int = 100 * 1024 * 1024  # 100 MB
    max_rows_in_memory: int = 500_000
    rate_limit_requests: int = 60
    rate_limit_window_seconds: int = 60
    auto_open_browser: bool = True
    log_level: str = "INFO"

    model_config = {"env_prefix": "DATALENS_"}

    @property
    def static_dir(self) -> Path:
        return _get_static_dir()

    @property
    def tables_dir(self) -> Path:
        return _get_tables_dir()


settings = Settings()

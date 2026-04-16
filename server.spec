# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec per DataLens Server.
Build: pyinstaller server.spec
Output: dist/DataLens-Server.exe
"""

import os
from pathlib import Path

ROOT = Path(SPECPATH)

a = Analysis(
    [str(ROOT / "run_server.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        # File statici del frontend
        (str(ROOT / "datalens" / "frontend" / "static"), "datalens/frontend/static"),
        # Dataset di default
        (str(ROOT / "datalens" / "tables"), "datalens/tables"),
    ],
    hiddenimports=[
        # FastAPI / Starlette
        "fastapi",
        "fastapi.middleware",
        "starlette",
        "starlette.middleware.base",
        "starlette.staticfiles",
        "starlette.routing",
        "uvicorn",
        "uvicorn.logging",
        "uvicorn.loops",
        "uvicorn.loops.auto",
        "uvicorn.protocols",
        "uvicorn.protocols.http",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan",
        "uvicorn.lifespan.on",
        # Pydantic
        "pydantic",
        "pydantic_settings",
        "pydantic.deprecated.class_validators",
        # Data
        "pandas",
        "pandas._libs",
        "pandas._libs.tslibs",
        "pandas._libs.tslibs.np_datetime",
        "pandas._libs.tslibs.nattype",
        "pandas._libs.tslibs.timedeltas",
        "pandas._libs.missing",
        "pandas.io.formats.style",
        "numpy",
        "scipy",
        "scipy.stats",
        # Multipart
        "multipart",
        "python_multipart",
        # Encoding detection
        "email.mime",
        "email.mime.multipart",
        # AnyIO
        "anyio",
        "anyio.from_thread",
        # App modules
        "datalens",
        "datalens.config",
        "datalens.server.app",
        "datalens.server.dependencies",
        "datalens.server.routes.upload",
        "datalens.server.routes.preview",
        "datalens.server.routes.analysis",
        "datalens.server.routes.query",
        "datalens.server.routes.cleaning",
        "datalens.server.middleware.security",
        "datalens.server.models.requests",
        "datalens.server.models.responses",
        "datalens.engine.dataset_manager",
        "datalens.engine.analyzer",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter", "matplotlib", "IPython", "jupyter",
        "pytest", "sphinx", "docutils",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="DataLens-Server",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,          # Mostra il terminale con l'indirizzo
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

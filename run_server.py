"""Standalone server launcher — apre solo il terminale con l'indirizzo del server."""

import logging
import os
import signal
import sys

# Abilita ANSI colors su Windows
if sys.platform == "win32":
    os.system("")


def main() -> None:
    from datalens.config import settings
    from datalens.server.app import create_app
    import uvicorn

    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)-8s %(message)s",
    )

    url      = f"http://{settings.host}:{settings.port}"
    api_docs = f"{url}/api/docs"

    print()
    print("\033[1;36m" + "=" * 52 + "\033[0m")
    print("\033[1;36m   DataLens Server\033[0m")
    print("\033[1;36m" + "=" * 52 + "\033[0m")
    print(f"\033[1m  Server:    \033[0m\033[4;32m{url}\033[0m")
    print(f"\033[1m  Swagger:   \033[0m\033[4;32m{api_docs}\033[0m")
    print(f"\033[1m  Tables:    \033[0m{settings.tables_dir}")
    print("\033[1;36m" + "-" * 52 + "\033[0m")
    print("  Premi CTRL+C per fermare il server")
    print("\033[1;36m" + "=" * 52 + "\033[0m")
    print()

    try:
        uvicorn.run(
            create_app(),
            host=settings.host,
            port=settings.port,
            log_level="info",
        )
    except OSError as e:
        if "10048" in str(e) or "address already in use" in str(e).lower():
            print(f"\n\033[1;31m[ERRORE] Porta {settings.port} già in uso.\033[0m")
            print(f"  Imposta DATALENS_PORT=<altra_porta> e riprova.\n")
        else:
            raise
    except KeyboardInterrupt:
        pass
    finally:
        print("\n\033[1;33m  Server fermato.\033[0m\n")
        # Forza la chiusura del processo — necessario su Windows con PyInstaller
        os._exit(0)


if __name__ == "__main__":
    main()

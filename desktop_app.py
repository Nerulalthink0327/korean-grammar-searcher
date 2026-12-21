"""韩语语法检索器 · offline Windows desktop edition.

One process starts a private loopback HTTP server on a free port and displays it
inside a native Edge WebView2 window.  No console, no external browser, no
background service left behind.  All bundled data is read-only.
"""
from __future__ import annotations

import ctypes
import logging
import os
import sys
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

APP_NAME = "韩语语法检索器"
APP_VERSION = "1.1.0"
APP_ID = "KoreanGrammarSearch"


def resource_root() -> Path:
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


def user_data_root() -> Path:
    override = os.environ.get("GRAMMAR_DESKTOP_HOME")
    if override:
        root = Path(override)
    else:
        local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        root = Path(local) / APP_ID
    root.mkdir(parents=True, exist_ok=True)
    return root


def setup_logging(folder: Path) -> logging.Logger:
    folder.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("grammar.desktop")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    handler = RotatingFileHandler(folder / "desktop.log", maxBytes=512_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger


def close_splash() -> None:
    """Close the PyInstaller boot splash once the real window is visible."""
    try:
        import pyi_splash  # type: ignore[import-not-found]  # only exists in a frozen build

        pyi_splash.close()
    except Exception:
        pass


def show_error(message: str) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(0, message, APP_NAME, 0x10)
    except Exception:
        pass


def main() -> int:
    import multiprocessing

    multiprocessing.freeze_support()
    home = user_data_root()
    log = setup_logging(home / "logs")
    log.info("==== %s %s starting ====", APP_NAME, APP_VERSION)
    log.info("frozen=%s python=%s exe=%s", getattr(sys, "frozen", False), sys.version.split()[0], sys.executable)
    server = None
    try:
        from http.server import ThreadingHTTPServer

        # Importing app validates the bundled database/assets before the window opens.
        started = time.perf_counter()
        from app import Handler

        class LocalServer(ThreadingHTTPServer):
            daemon_threads = True
            allow_reuse_address = False

        server = LocalServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.15}, name="local-grammar-http", daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{port}/?app=desktop"
        log.info("local server ready on 127.0.0.1:%s in %.2fs", port, time.perf_counter() - started)

        import webview

        webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = False
        root = resource_root()
        icon_path = root / "assets" / "app.ico"
        profile = home / "webview"
        profile.mkdir(parents=True, exist_ok=True)
        window = webview.create_window(
            APP_NAME,
            url,
            width=1320,
            height=900,
            min_size=(400, 620),
            background_color="#FFFFFF",
            text_select=True,
            confirm_close=False,
        )

        shown = {"done": False}

        def on_shown() -> None:
            if shown["done"]:
                return
            shown["done"] = True
            log.info("native window shown; closing boot splash")
            close_splash()

        window.events.shown += on_shown
        log.info("starting Edge WebView2 GUI")
        webview.start(
            gui="edgechromium",
            debug=False,
            private_mode=False,
            storage_path=str(profile),
            icon=str(icon_path) if icon_path.exists() else None,
        )
        log.info("window closed normally")
        return 0
    except Exception as exc:
        log.exception("desktop startup/runtime failed")
        close_splash()
        show_error(f"{APP_NAME}启动失败。\n\n{type(exc).__name__}: {exc}\n\n日志：{home / 'logs' / 'desktop.log'}")
        return 1
    finally:
        close_splash()
        if server is not None:
            try:
                server.shutdown()
                server.server_close()
            except Exception:
                pass
        log.info("==== exit ====")
        for h in list(log.handlers):
            try:
                h.flush()
                h.close()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())

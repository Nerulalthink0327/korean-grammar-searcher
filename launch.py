"""Open the local grammar search site in the default browser.

If the server is already running (for example while indexing in the
background), this only opens the page. Otherwise it starts the standard-library
server in this process and opens the page once the port is reachable.
"""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
import webbrowser

from app import HOST, PORT

URL = f"http://{HOST}:{PORT}/"


def is_listening() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.35):
            return True
    except OSError:
        return False


def open_when_ready() -> None:
    for _ in range(80):
        if is_listening():
            webbrowser.open(URL, new=2)
            return
        time.sleep(0.15)
    print(f"请稍后手动打开：{URL}", flush=True)


def main() -> None:
    if is_listening():
        print(f"搜索服务已在运行：{URL}", flush=True)
        webbrowser.open(URL, new=2)
        return
    threading.Thread(target=open_when_ready, daemon=True).start()
    print("正在启动本地搜索服务。使用期间请保持此窗口开启，按 Ctrl+C 可停止。", flush=True)
    from app import main as serve
    serve()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as exc:  # keep the console open for a readable error when double-clicked
        print(f"启动失败：{exc}", flush=True)
        if getattr(sys, "frozen", False) or os.environ.get("SESSIONNAME"):
            input("按回车键关闭…")
        raise SystemExit(1)

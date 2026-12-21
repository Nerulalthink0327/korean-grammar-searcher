"""Rebuild the standalone Windows desktop executable.

Usage (from the project directory, using the project's Python environment):
    python packaging/build_desktop.py
    python packaging/build_desktop.py --skip-assets

Outputs build/dist/韩语语法检索器.exe.  Pass --install to also copy it to the
current user's Desktop.  The original PDFs and the project database are never
modified; SQLite's backup API makes a consistent read-only staging snapshot.
"""
from __future__ import annotations

import argparse
import os
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
STAGE = BUILD / "payload"
APP_NAME = "韩语语法检索器"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-assets", action="store_true", help="reuse existing assets/")
    ap.add_argument("--install", action="store_true", help="copy final exe to the Windows Desktop")
    args = ap.parse_args()
    os.chdir(ROOT)
    if not args.skip_assets:
        subprocess.run([sys.executable, str(ROOT / "packaging" / "make_assets.py")], check=True)
    for rel in ["static/index.html", "static/style.css", "static/app.js", "static/favicon.svg", "assets/app.ico", "assets/splash.png"]:
        if not (ROOT / rel).is_file():
            raise SystemExit(f"missing payload file: {rel}")
    (STAGE / "data").mkdir(parents=True, exist_ok=True)
    # SQLite online backup: consistent single-file snapshot even while the dev preview is running.
    src = sqlite3.connect(f"file:{ROOT / 'data' / 'grammar.db'}?mode=ro", uri=True)
    dst = sqlite3.connect(STAGE / "data" / "grammar.db")
    with dst:
        src.backup(dst)
    check = dst.execute("PRAGMA quick_check").fetchone()[0]
    counts = dst.execute("SELECT book_id, COUNT(*) FROM pages WHERE status='done' GROUP BY book_id ORDER BY book_id").fetchall()
    dst.close()
    src.close()
    if check != "ok" or sum(n for _, n in counts) != 3068:
        raise SystemExit(f"database snapshot failed validation: {check}, {counts}")
    print("[build] staged DB snapshot:", counts, flush=True)
    pages = ROOT / "data" / "pages"
    for book in ("latest", "baifeng", "guoyu"):
        n = sum(1 for p in (pages / book).glob("*.jpg"))
        if n == 0:
            raise SystemExit(f"missing pages: {book}")
        print(f"[build] staging pages/{book}: {n}", flush=True)

    # Optional private corpus profiles used by the full-text/concept search.
    # They are data files supplied by the user (never committed); when present
    # in the build workspace, bundle them beside the database so Chinese and
    # Korean homepage searches for 《国语文法》 keep working in the frozen app.
    profile_files = [
        ROOT / "data" / name
        for name in ("guoyu_toc.json", "guoyu_back.json", "guoyu_terms.json")
    ]
    profile_files = [p for p in profile_files if p.is_file()]
    if profile_files:
        print("[build] staging corpus profiles:", ", ".join(p.name for p in profile_files), flush=True)

    dist = BUILD / "dist"
    work = BUILD / "pyinstaller"
    spec = BUILD / "spec"
    for d in (dist, work, spec):
        d.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--onefile", "--windowed", "--noupx",
        "--name", APP_NAME,
        "--icon", str(ROOT / "assets" / "app.ico"),
        "--splash", str(ROOT / "assets" / "splash.png"),
        "--runtime-hook", str(ROOT / "packaging" / "pyi_rth_pythonnet.py"),
        "--version-file", str(ROOT / "packaging" / "version_info.txt"),
        "--distpath", str(dist), "--workpath", str(work), "--specpath", str(spec),
        "--add-data", f"{ROOT / 'static'};static",
        "--add-data", f"{ROOT / 'VERSION'};.",
        "--add-data", f"{STAGE / 'data' / 'grammar.db'};data",
        "--add-data", f"{pages / 'latest'};data/pages/latest",
        "--add-data", f"{pages / 'baifeng'};data/pages/baifeng",
        "--add-data", f"{pages / 'guoyu'};data/pages/guoyu",
        "--add-data", f"{ROOT / 'assets'};assets",
        "--hidden-import", "webview.platforms.winforms",
        "--hidden-import", "webview.platforms.edgechromium",
        "--collect-data", "webview",
        "--exclude-module", "PyQt5",
        "--exclude-module", "PyQt6",
        "--exclude-module", "PySide2",
        "--exclude-module", "PySide6",
        "--exclude-module", "gi",
        "--exclude-module", "gtk",
        "--exclude-module", "playwright",
        "--exclude-module", "onnxruntime",
        "--exclude-module", "rapidocr_onnxruntime",
        "--exclude-module", "fitz",
        "--exclude-module", "numpy",
        "--exclude-module", "PIL",
        str(ROOT / "desktop_app.py"),
    ]
    for profile in profile_files:
        # --add-data entries must precede the script path; insert before it.
        cmd[-1:-1] = ["--add-data", f"{profile};data"]
    t0 = time.time()
    print("[build] starting PyInstaller...", flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT)
    exe = dist / f"{APP_NAME}.exe"
    if not exe.is_file():
        raise SystemExit(f"missing built exe: {exe}")
    print(f"[build] done in {time.time() - t0:.1f}s: {exe} ({exe.stat().st_size:,} bytes)", flush=True)
    if args.install:
        desktop = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop"
        # Respect a redirected Desktop known to Windows when available.
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
            desktop = Path(os.path.expandvars(winreg.QueryValueEx(key, "Desktop")[0]))
            winreg.CloseKey(key)
        except Exception:
            pass
        desktop.mkdir(parents=True, exist_ok=True)
        target = desktop / f"{APP_NAME}.exe"
        print(f"[build] copying to {target}", flush=True)
        shutil.copy2(exe, target)
        print(f"[build] installed: {target} ({target.stat().st_size:,} bytes)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

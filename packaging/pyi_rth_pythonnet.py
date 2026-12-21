"""PyInstaller runtime hook: make bundled pythonnet discover its native host.

pywebview's WinForms/EdgeChromium backend imports pythonnet's ``clr`` module.
Inside a frozen one-file bundle Python.Runtime.dll must find the bundled
pythonXY.dll and the WebView2 interop assemblies explicitly.  This hook runs
before any application module is imported.
"""
import os
import sys

if sys.platform == "win32":
    base = os.path.abspath(getattr(sys, "_MEIPASS", os.path.dirname(sys.executable)))
    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    runtime_dir = os.path.join(base, "pythonnet", "runtime")
    webview_lib_dir = os.path.join(base, "webview", "lib")
    dll_name = f"python{sys.version_info[0]}{sys.version_info[1]}.dll"
    candidates = [
        os.path.join(base, dll_name),
        os.path.join(base, "pythonnet", "runtime", dll_name),
        os.path.join(exe_dir, dll_name),
    ]
    # Belt-and-braces: also look in immediate dependency subdirectories.
    if os.path.isdir(base):
        for entry in os.listdir(base):
            candidate = os.path.join(base, entry, dll_name)
            if os.path.isfile(candidate):
                candidates.append(candidate)
    for candidate in candidates:
        if os.path.isfile(candidate):
            os.environ["PYTHONNET_PYDLL"] = candidate
            break
    os.environ.setdefault("PYTHONNET_RUNTIME", "netfx")

    search_dirs = []
    for folder in (base, exe_dir, runtime_dir, webview_lib_dir):
        if os.path.isdir(folder) and folder not in search_dirs:
            search_dirs.append(folder)
    # Keep this handle alive for the lifetime of the process.
    os._grammar_dll_handles = []
    if hasattr(os, "add_dll_directory"):
        for folder in search_dirs:
            try:
                os._grammar_dll_handles.append(os.add_dll_directory(folder))
            except OSError:
                pass
    old_path = os.environ.get("PATH", "")
    os.environ["PATH"] = os.pathsep.join(search_dirs + ([old_path] if old_path else []))

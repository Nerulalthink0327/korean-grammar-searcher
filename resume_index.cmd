@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo Indexing environment not found. See README.md.
  pause
  exit /b 1
)
if not exist "logs" mkdir "logs"
echo Rendering any missing pages...
"%PY%" indexer.py render --skip-existing >> logs\resume.log 2>&1
if errorlevel 1 (
  echo Render failed. See logs\resume.log
  pause
  exit /b 1
)
echo Recognizing remaining pages with OCR. Keep this window open...
"%PY%" indexer.py ocr --workers 2 --retry-failed >> logs\resume.log 2>&1
if errorlevel 1 (
  echo OCR failed. See logs\resume.log
  pause
  exit /b 1
)
echo Indexing complete. Refresh the search page.
pause

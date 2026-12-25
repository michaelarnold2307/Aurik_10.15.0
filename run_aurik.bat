@echo off
REM Aurik 10 — Windows-Launcher (§VI Startup-Vertrag: python -B, GPU-Detection im Hauptthread)
cd /d "%~dp0"
.venv_aurik\Scripts\python.exe -B -m cli.aurik_cli %*
if errorlevel 1 (
    echo.
    echo [FEHLER] Aurik wurde mit Code %errorlevel% beendet.
    pause
)

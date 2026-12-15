@echo off
title Drawing Size Reducer
cd /d "%~dp0"

where python >nul 2>nul
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Install it from https://www.python.org/downloads/
    echo and tick "Add Python to PATH" during setup.
    echo.
    echo Or download DrawingReducer.exe, which needs no Python.
    pause
    exit /b 1
)

python -c "import PIL, numpy, img2pdf, pikepdf, pypdfium2" >nul 2>nul
if errorlevel 1 (
    echo First-time setup: installing libraries, please wait...
    python -m pip install --quiet --disable-pip-version-check -r requirements.txt
    if errorlevel 1 (
        echo Setup failed. Check your internet connection and try again.
        pause
        exit /b 1
    )
)

start "" pythonw reduce_app.py
exit

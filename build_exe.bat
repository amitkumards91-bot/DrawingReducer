@echo off
title Build DrawingReducer.exe
cd /d "%~dp0"
echo This builds DrawingReducer.exe, a single file that runs WITHOUT Python.
echo You need Python on THIS computer only to build it. It takes a few minutes.
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo Python is not installed or not in PATH.
    echo Install it from https://www.python.org/downloads/ and tick "Add Python to PATH".
    pause
    exit /b 1
)

python -m venv build_env
if errorlevel 1 ( echo Could not create the build environment. & pause & exit /b 1 )
call build_env\Scripts\activate
python -m pip install --quiet --disable-pip-version-check --upgrade pip
pip install --quiet --disable-pip-version-check -r requirements-build.txt
if errorlevel 1 ( echo Could not install the libraries. Check your internet connection. & pause & exit /b 1 )

pyinstaller --noconfirm --clean --onefile --windowed --name DrawingReducer reduce_app.py
if errorlevel 1 ( echo Build failed. & pause & exit /b 1 )

echo.
echo Done!  Your program is:  %cd%\dist\DrawingReducer.exe
echo Copy that single file to any Windows computer and double-click it.
pause

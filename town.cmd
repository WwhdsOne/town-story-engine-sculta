@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "TOWN_BIN=%~dp0.cache\studio\venv\Scripts"
if not exist "%TOWN_BIN%\python.exe" (
    echo Please run install.ps1 -Local first. 1>&2
    exit /b 1
)
set "PATH=%TOWN_BIN%;%PATH%"
set "PYTHONUTF8=1"
set "PYTHONHOME="
set "PYTHONPATH="
set "IMAGEIO_FFMPEG_EXE="
"%TOWN_BIN%\python.exe" town.py %*
exit /b %errorlevel%

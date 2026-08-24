@echo off
setlocal
chcp 65001 >nul
title Text Embedder Launcher
cd /d "%~dp0"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0launcher.ps1" -App text
set "taskExitCode=%ERRORLEVEL%"

if not "%taskExitCode%"=="0" (
    echo.
    echo Unable to open Text Embedder. Review the error above.
    pause
)

exit /b %taskExitCode%

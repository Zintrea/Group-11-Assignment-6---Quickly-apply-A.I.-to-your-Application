@echo off
setlocal
chcp 65001 >nul
title Unified Flask AI Lab Launcher
cd /d "%~dp0"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0launcher.ps1" -App image
set "taskExitCode=%ERRORLEVEL%"

if not "%taskExitCode%"=="0" (
    echo.
    echo Unable to open Unified Flask AI Lab. Review the error above.
    pause
)

exit /b %taskExitCode%

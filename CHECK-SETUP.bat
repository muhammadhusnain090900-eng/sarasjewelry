@echo off
chcp 65001 >nul
title Setup check
cd /d "%~dp0"
python tools\check_setup.py
echo.
pause

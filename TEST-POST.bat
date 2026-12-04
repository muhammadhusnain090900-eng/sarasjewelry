@echo off
chcp 65001 >nul
title Test post (lagegi nahi)
cd /d "%~dp0"
python -m src.daily --dry-run
if exist output start "" output
echo.
pause

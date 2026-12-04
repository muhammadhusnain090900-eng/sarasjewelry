@echo off
chcp 65001 >nul
title Website preview
cd /d "%~dp0"
python -m src.website
if exist site\index.html start "" site\index.html
echo.
pause

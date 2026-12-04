@echo off
chcp 65001 >nul
title Meta setup
cd /d "%~dp0"
python tools\meta_setup.py
echo.
pause

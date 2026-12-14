@echo off
cd /d "%~dp0"
python -B pause.py
if errorlevel 1 pause

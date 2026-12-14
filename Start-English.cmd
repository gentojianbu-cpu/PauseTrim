@echo off
cd /d "%~dp0"
python -B pause.py --en
if errorlevel 1 pause


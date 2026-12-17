@echo off
cd /d "%~dp0"
start "Mototour Watchdog" "%~dp0venv\Scripts\python.exe" watchdog.py

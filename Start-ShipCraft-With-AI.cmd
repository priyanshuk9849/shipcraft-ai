@echo off
cd /d "%~dp0"
where python >nul 2>nul || (echo Install Python 3.11+ first & pause & exit /b 1)
if not exist .venv\Scripts\python.exe python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 (pause & exit /b 1)
.venv\Scripts\python.exe setup_cpu.py
if errorlevel 1 (pause & exit /b 1)
pause

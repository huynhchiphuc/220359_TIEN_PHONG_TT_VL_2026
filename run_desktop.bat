@echo off
cd /d "%~dp0"
echo Khoi dong ComicCraft AI Desktop bang moi truong ao (.venv)...
.venv\Scripts\python.exe desktop\main.py
if %errorlevel% neq 0 (
    echo.
    echo [LOI] Khong the khoi chay ung dung bang .venv.
    echo Dang thu khoi chay bang venv...
    venv\Scripts\python.exe desktop\main.py
)
pause

@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1

if not exist ".venv\Scripts\python.exe" (
    echo 还没有安装。请先双击 setup.bat。
    pause
    exit /b 1
)

if not exist "config.yaml" (
    echo 还没有完成首次设置。请先双击 setup.bat。
    pause
    exit /b 1
)

call ".venv\Scripts\activate.bat"
python -m app.main
if errorlevel 1 pause

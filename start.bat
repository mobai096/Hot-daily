@echo off
echo 🔥 Hot Daily 启动中...
echo.

cd /d "%~dp0"

REM 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ 未检测到 Python，请先安装 Python 3.10+
    echo    下载: https://www.python.org/downloads/
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist ".venv" (
    echo 📦 首次运行，创建虚拟环境...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    pip install -e .
) else (
    call .venv\Scripts\activate.bat
)

echo ✅ 启动 Web 界面...
echo.
hot-daily web

pause

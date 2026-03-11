@echo off
chcp 65001 >nul
title AI Note Backend Server
echo ========================================
echo   安装兼容版本的 SQLAlchemy
echo ========================================
echo.

cd /d "%~dp0"

echo 正在安装 SQLAlchemy 1.4.x...
.conda\python.exe -m pip install "sqlalchemy>=1.4,<2.0" --force-reinstall

echo.
echo 完成！现在启动后端...
echo.

.conda\python.exe -m uvicorn backend.app.main:app --reload --port 8000 --host 127.0.0.1

pause

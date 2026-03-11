@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================
echo 后端启动测试
echo ========================================
echo.

echo [1] 测试模块导入...
python -c "import sys; sys.path.insert(0, '.'); from app.main import app; print('模块加载成功!')"

if errorlevel 1 (
    echo.
    echo 模块导入失败，请检查错误信息
    pause
    exit /b 1
)

echo.
echo [2] 启动后端服务...
echo 服务地址: http://127.0.0.1:8000
echo API文档: http://127.0.0.1:8000/docs
echo.

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

pause

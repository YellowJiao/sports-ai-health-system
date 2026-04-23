@echo off
chcp 65001 >nul
title 体育智能诊断系统启动器

echo ========================================
echo    体育智能诊断系统 - 一键启动器
echo ========================================
echo.

cd /d "%~dp0"

echo [1/3] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.8+
    echo 下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)
echo [OK] Python环境已就绪

echo.
echo [2/3] 检查并安装依赖包...
python -m pip install --upgrade pip >nul 2>&1

set "DEPS=streamlit pandas openpyxl requests openai"
set "MISSING="

for %%p in (%DEPS%) do (
    python -c "import %%p" 2>nul
    if errorlevel 1 (
        echo     - 安装缺失包: %%p
        python -m pip install %%p >nul 2>&1
        if errorlevel 1 (
            echo [错误] 安装 %%p 失败
            set "MISSING=%%p"
        )
    ) else (
        echo     - %%p ... OK
    )
)

if defined MISSING (
    echo.
    echo [错误] 部分依赖安装失败，请手动运行:
    echo    pip install %MISSING%
    pause
    exit /b 1
)

echo.
echo [3/3] 启动应用程序...
echo ========================================
echo.
echo 请在浏览器中访问: http://localhost:8501
echo 按 Ctrl+C 可停止服务
echo.
streamlit run app.py --server.port 8501

pause

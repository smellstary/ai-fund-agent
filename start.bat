@echo off
echo ========================================
echo AI 基金智能体 - Windows 启动脚本
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请先安装Python 3.10+
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist ".venv" (
    echo [信息] 创建虚拟环境...
    python -m venv .venv
)

REM 激活虚拟环境
echo [信息] 激活虚拟环境...
call .venv\Scripts\activate.bat

REM 检查并安装依赖
echo [信息] 检查依赖...
pip install -r requirements.txt -q

REM 检查.env文件
if not exist ".env" (
    echo [警告] 未找到.env文件，正在从.env.example创建...
    copy .env.example .env
    echo.
    echo ========================================
    echo 请编辑.env文件配置你的API密钥！
    echo ========================================
    echo.
)

REM 启动程序
echo [信息] 启动AI基金智能体...
echo.
python main.py

pause

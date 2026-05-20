#!/bin/bash

echo "========================================"
echo "AI 基金智能体 - Linux/Mac 启动脚本"
echo "========================================"
echo ""

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "[错误] 未检测到Python3，请先安装Python 3.10+"
    exit 1
fi

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "[信息] 创建虚拟环境..."
    python3 -m venv .venv
fi

# 激活虚拟环境
echo "[信息] 激活虚拟环境..."
source .venv/bin/activate

# 检查并安装依赖
echo "[信息] 检查依赖..."
pip install -r requirements.txt -q

# 检查.env文件
if [ ! -f ".env" ]; then
    echo "[警告] 未找到.env文件，正在从.env.example创建..."
    cp .env.example .env
    echo ""
    echo "========================================"
    echo "请编辑.env文件配置你的API密钥！"
    echo "========================================"
    echo ""
fi

# 启动程序
echo "[信息] 启动AI基金智能体..."
echo ""
python3 main.py

#!/bin/bash
echo "🔥 Hot Daily 启动中..."
echo ""

cd "$(dirname "$0")"

# 检查 Python
if ! command -v python3 &>/dev/null; then
    echo "❌ 未检测到 Python，请先安装 Python 3.10+"
    exit 1
fi

# 检查虚拟环境
if [ ! -d ".venv" ]; then
    echo "📦 首次运行，创建虚拟环境..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e .
else
    source .venv/bin/activate
fi

echo "✅ 启动 Web 界面..."
echo ""
hot-daily web

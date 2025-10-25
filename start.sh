#!/bin/bash

# 加密货币信号监控系统启动脚本

echo "================================"
echo "加密货币信号监控系统"
echo "================================"
echo ""

# 检查Python是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误: 未找到Python3，请先安装Python 3.8+"
    exit 1
fi

# 检查Redis是否运行
if ! command -v redis-cli &> /dev/null; then
    echo "警告: 未找到redis-cli，请确保Redis已安装"
else
    if ! redis-cli ping &> /dev/null; then
        echo "警告: Redis未运行，正在尝试启动..."
        if command -v brew &> /dev/null; then
            brew services start redis
        elif command -v systemctl &> /dev/null; then
            sudo systemctl start redis
        else
            echo "请手动启动Redis服务"
        fi
    else
        echo "✓ Redis运行正常"
    fi
fi

# 检查依赖是否安装
echo ""
echo "检查依赖..."
if ! python3 -c "import ccxt" &> /dev/null; then
    echo "依赖未安装，正在安装..."
    pip3 install -r requirements.txt
else
    echo "✓ 依赖已安装"
fi

# 检查配置文件
echo ""
if [ ! -f "config.py" ]; then
    echo "错误: 未找到config.py配置文件"
    echo "请复制config_example.py为config.py并填写配置"
    exit 1
else
    echo "✓ 配置文件存在"
fi

# 启动程序
echo ""
echo "================================"
echo "正在启动监控系统..."
echo "按 Ctrl+C 停止程序"
echo "================================"
echo ""

python3 main.py


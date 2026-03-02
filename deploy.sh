#!/bin/bash
# ==========================================
# Silver Sentinel Monitor - VPS 部署脚本
# ==========================================

set -e

echo "=========================================="
echo "  Silver Sentinel Monitor - VPS 部署"
echo "=========================================="

# 1. 创建用户（如需）
echo "[1/5] 创建工作目录..."
SENTINEL_DIR="/opt/sentinel"
sudo mkdir -p $SENTINEL_DIR
sudo chown $USER:$USER $SENTINEL_DIR
cd $SENTINEL_DIR

# 2. 上传文件
echo "[2/5] 上传文件..."
# 如果本地运行，会自动复制当前目录文件
# 如果远程部署，需要手动上传以下文件：
# - sentinel.py
# - config.json
# - data_fetcher.py
# - notifier.py
# - database.py
# - news_monitor.py
# - requirements.txt

# 3. 安装依赖
echo "[3/5] 安装依赖..."
sudo apt update
sudo apt install -y python3 python3-pip python3-venv

# 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装Python依赖
pip install --upgrade pip
pip install -r requirements.txt

# 4. 配置
echo "[4/5] 配置 Telegram..."
echo "请编辑 config.json 设置 Telegram Bot Token 和 Chat ID"
echo ""
echo "获取 Token 方法:"
echo "1. 在 Telegram @BotFather 创建新机器人"
echo "2. 获取 bot_token"
echo "3. 与机器人对话，获取 chat_id"
echo ""
read -p "按回车继续..."

# 5. 创建 Systemd 服务
echo "[5/5] 创建系统服务..."

sudo cp sentinel.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable sentinel
sudo systemctl start sentinel

echo ""
echo "=========================================="
echo "  部署完成！"
echo "=========================================="
echo ""
echo "查看状态:"
echo "  sudo systemctl status sentinel"
echo ""
echo "查看日志:"
echo "  sudo journalctl -u sentinel -f"
echo ""
echo "重启服务:"
echo "  sudo systemctl restart sentinel"
echo ""
echo "停止服务:"
echo "  sudo systemctl stop sentinel"
echo ""

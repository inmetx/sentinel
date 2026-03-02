# Silver Sentinel Monitor - VPS 部署指南

## 方式一：一键部署（推荐）

### 1. 准备 VPS

```bash
# 连接 VPS
ssh user@your-vps-ip

# 创建工作目录
mkdir -p ~/sentinel
cd ~/sentinel
```

### 2. 下载代码

```bash
# 方法A: 从本地上传
# 打包: cd C:\Users\imtel\Desktop\fsdownload\sentinel && zip -r sentinel.zip *
# 上传: 使用 FTP/Scp 上传到 VPS

# 方法B: 直接克隆（如果有Git仓库）
git clone <your-repo-url>
```

### 3. 运行部署脚本

```bash
chmod +x deploy.sh
./deploy.sh
```

### 4. 配置 Telegram

编辑 `config.json`:

```json
{
  "notification": {
    "telegram": {
      "enabled": true,
      "bot_token": "你的BOT_TOKEN",
      "chat_id": "你的CHAT_ID"
    }
  }
}
```

重启服务：
```bash
sudo systemctl restart sentinel
```

---

## 方式二：手动部署

### 1. 安装依赖

```bash
sudo apt update
sudo apt install -y python3 python3-pip git

# 创建虚拟环境
cd /opt/sentinel
python3 -m venv venv
source venv/bin/activate

pip install -r requirements.txt
```

### 2. 配置

```bash
cp config.json config.json.bak
nano config.json
# 修改 Telegram 配置
```

### 3. 测试运行

```bash
python sentinel.py
# 确认正常工作，然后 Ctrl+C 停止
```

### 4. 配置 Systemd

```bash
sudo cp sentinel.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable sentinel
sudo systemctl start sentinel
```

---

## 方式三：Docker 部署

```bash
# 创建 Dockerfile
cat > Dockerfile << 'EOF'
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
CMD ["python", "sentinel.py"]
EOF

# 构建运行
docker build -t sentinel .
docker run -d --name sentinel -v $(pwd)/data:/app/data sentinel
```

---

## 获取 Telegram 配置

### 1. 创建机器人

1. 打开 Telegram
2. 搜索 @BotFather
3. 发送 /newbot
4. 按照提示设置名称和用户名
5. 复制 bot token

### 2. 获取 Chat ID

1. 搜索 @userinfobot
2. 发送 /start
3. 复制数字 ID

---

## 常用命令

| 命令 | 说明 |
|------|------|
| `sudo systemctl status sentinel` | 查看状态 |
| `sudo journalctl -u sentinel -f` | 实时日志 |
| `sudo systemctl restart sentinel` | 重启 |
| `sudo systemctl stop sentinel` | 停止 |

---

## 故障排除

### 日志显示连接失败

```bash
# 检查网络
curl https://fund.eastmoney.com

# 如果无法访问，检查防火墙或代理
```

### Telegram 发送失败

```bash
# 测试 bot token
curl "https://api.telegram.org/bot<TOKEN>/getMe"

# 检查 chat_id 是否正确
curl "https://api.telegram.org/bot<TOKEN>/getUpdates"
```

### 服务启动失败

```bash
# 查看详细错误
journalctl -u sentinel -e
```

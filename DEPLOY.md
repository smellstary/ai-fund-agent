# AI 基金智能体系统 - 部署指南

## 环境要求

- Python 3.10+
- pip
- (可选) Docker 20+

## 快速部署

### 1. 克隆仓库

```bash
git clone https://github.com/smellstary/ai-fund-agent.git
cd ai-fund-agent
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
# 可选：机器学习支持
pip install scikit-learn pandas numpy
# 可选：测试框架
pip install pytest pytest-asyncio
```

### 3. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的 API 密钥
nano .env
```

### 4. 运行系统

```bash
# 测试模式（推荐首次运行）
python main.py

# 或使用启动脚本
chmod +x start.sh
./start.sh
```

### 5. 访问 Dashboard

```bash
streamlit run app.py
# 访问 http://localhost:8501
```

## Docker 部署

### 构建镜像

```bash
docker build -t ai-fund-agent .
```

### 运行容器

```bash
docker run -d \
  --name ai-fund-agent \
  --env-file .env \
  -p 8501:8501 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  ai-fund-agent
```

### Docker Compose

```yaml
version: '3.8'
services:
  ai-fund-agent:
    build: .
    container_name: ai-fund-agent
    env_file: .env
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    restart: unless-stopped
```

## systemd 服务部署

### 创建服务文件

```bash
sudo nano /etc/systemd/system/ai-fund-agent.service
```

```ini
[Unit]
Description=AI Fund Agent System
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/ai-fund-agent
Environment=PATH=/path/to/venv/bin
ExecStart=/path/to/venv/bin/python main.py
Restart=always
RestartSec=30

[Install]
WantedBy=multi-user.target
```

### 启用服务

```bash
sudo systemctl daemon-reload
sudo systemctl enable ai-fund-agent
sudo systemctl start ai-fund-agent
sudo systemctl status ai-fund-agent
```

## 监控与日志

### 查看日志

```bash
# 应用日志
tail -f logs/app.log

# 错误日志
tail -f logs/error.log

# systemd 日志
journalctl -u ai-fund-agent -f
```

### 健康检查

```bash
# 检查进程状态
ps aux | grep main.py

# 检查端口
netstat -tlnp | grep 8501
```

## 故障排查

### 常见问题

1. **依赖安装失败**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt --no-cache-dir
   ```

2. **WebSocket 连接失败**
   - 检查网络连接
   - 确认防火墙未阻止 WebSocket 端口

3. **内存不足**
   - 调整 `MAX_RETRIES` 和 `REQUEST_TIMEOUT`
   - 考虑增加系统内存

## 安全建议

1. **永远不要提交 `.env` 文件**
2. **定期更新依赖包**
3. **使用防火墙限制访问**
4. **启用日志轮转**
5. **定期备份数据目录**

## 开发

### 运行测试

```bash
pytest tests/ -v
```

### 代码风格

```bash
# 安装 linter
pip install flake8 black

# 格式化
black .

# 检查
flake8 .
```

## 许可证

详见 LICENSE 文件。

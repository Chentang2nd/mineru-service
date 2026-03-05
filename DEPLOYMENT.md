# MinerU 服务部署文档

## 云服务器部署指南

### 1. 准备工作

#### 1.1 服务器要求

**最低配置：**
- CPU: 4 核
- 内存: 8GB
- GPU: NVIDIA GPU（推荐 T4/V100/A10/RTX 系列）
- 存储: 50GB
- 系统: Ubuntu 22.04 LTS

**推荐配置：**
- CPU: 8 核+
- 内存: 16GB+
- GPU: NVIDIA A10/RTX 4090
- 存储: 100GB+

#### 1.2 云服务商推荐

- **阿里云**: GPU 实例 gn6（T4）/ gn7（A10）
- **腾讯云**: GPU 云服务器 GT4/GN10X
- **AWS**: EC2 g4dn / g5 实例
- **Google Cloud**: N1 with NVIDIA T4/V100
- **Azure**: NC 系列 VM

### 2. 环境准备

#### 2.1 安装 NVIDIA 驱动和 CUDA

```bash
# 更新系统
sudo apt-get update
sudo apt-get upgrade -y

# 安装 NVIDIA 驱动
sudo apt-get install -y ubuntu-drivers-common
sudo ubuntu-drivers autoinstall

# 重启
sudo reboot

# 验证驱动
nvidia-smi
```

#### 2.2 安装 Docker 和 NVIDIA Container Toolkit

```bash
# 安装 Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh

# 启动 Docker
sudo systemctl start docker
sudo systemctl enable docker

# 安装 NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | \
    sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit

# 重启 Docker
sudo systemctl restart docker

# 验证 GPU 支持
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

### 3. 部署 MinerU 服务

#### 3.1 上传代码

```bash
# 方式 1: 使用 Git
cd /opt
sudo git clone <your-repo-url> mineru_service
cd mineru_service

# 方式 2: 使用 SCP/FTP 上传
# 将本地打包的 mineru_service.zip 上传到服务器
cd /opt
sudo unzip mineru_service.zip
cd mineru_service
```

#### 3.2 配置环境变量

```bash
# 复制配置文件
cp .env.example .env

# 编辑配置
nano .env
```

修改以下配置：
```env
HOST=0.0.0.0
PORT=8000
MAX_FILE_SIZE_MB=200
ENABLE_GPU=true
```

#### 3.3 使用 Docker Compose 部署

```bash
# 构建并启动服务
sudo docker-compose up -d

# 查看日志
sudo docker-compose logs -f

# 检查服务状态
sudo docker-compose ps
```

#### 3.4 验证部署

```bash
# 健康检查
curl http://localhost:8000/health

# 测试解析（上传测试 PDF）
curl -X POST http://localhost:8000/api/v1/parse \
  -F "file=@test.pdf" \
  -F "extract_tables=true"
```

### 4. 配置防火墙和安全组

#### 4.1 开放端口

```bash
# Ubuntu UFW
sudo ufw allow 8000/tcp
sudo ufw reload

# 或使用 iptables
sudo iptables -A INPUT -p tcp --dport 8000 -j ACCEPT
sudo iptables-save
```

#### 4.2 云服务商安全组

在云服务商控制台添加入站规则：
- 协议: TCP
- 端口: 8000
- 源: 你的 Academic RAG 服务器 IP（或 0.0.0.0/0）

### 5. 配置 Nginx 反向代理（可选）

#### 5.1 安装 Nginx

```bash
sudo apt-get install -y nginx
```

#### 5.2 配置反向代理

创建 `/etc/nginx/sites-available/mineru`:

```nginx
server {
    listen 80;
    server_name your-domain.com;  # 替换为你的域名或 IP

    client_max_body_size 200M;  # 允许上传大文件

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # 超时设置
        proxy_connect_timeout 300;
        proxy_send_timeout 300;
        proxy_read_timeout 300;
    }
}
```

启用配置：
```bash
sudo ln -s /etc/nginx/sites-available/mineru /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

#### 5.3 配置 HTTPS（推荐）

```bash
# 安装 Certbot
sudo apt-get install -y certbot python3-certbot-nginx

# 获取证书
sudo certbot --nginx -d your-domain.com

# 自动续期
sudo certbot renew --dry-run
```

### 6. 监控和日志

#### 6.1 查看服务日志

```bash
# Docker 日志
sudo docker-compose logs -f mineru-service

# 应用日志
tail -f logs/mineru_service.log
```

#### 6.2 GPU 监控

```bash
# 实时监控 GPU
watch -n 1 nvidia-smi

# 或安装 nvtop
sudo apt-get install -y nvtop
nvtop
```

#### 6.3 配置 Prometheus + Grafana（可选）

创建 `docker-compose.monitoring.yml`:

```yaml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus-data:/prometheus

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana-data:/var/lib/grafana

volumes:
  prometheus-data:
  grafana-data:
```

启动监控：
```bash
sudo docker-compose -f docker-compose.monitoring.yml up -d
```

### 7. 性能优化

#### 7.1 调整 Worker 数量

编辑 `.env`:
```env
# CPU 核心数 * 2 + 1
WORKERS=8
```

#### 7.2 GPU 内存优化

编辑 `config/config.yaml`:
```yaml
performance:
  gpu_memory_limit: 0.8  # 使用 80% GPU 内存
```

#### 7.3 缓存优化

```bash
# 增加系统缓存
sudo sysctl -w vm.max_map_count=262144
```

### 8. 备份和恢复

#### 8.1 备份配置和数据

```bash
# 创建备份脚本
cat > /opt/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR=/backup/mineru-$(date +%Y%m%d)
mkdir -p $BACKUP_DIR

# 备份配置
cp -r /opt/mineru_service/config $BACKUP_DIR/
cp /opt/mineru_service/.env $BACKUP_DIR/

# 备份日志
cp -r /opt/mineru_service/logs $BACKUP_DIR/

# 压缩
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR

echo "Backup completed: $BACKUP_DIR.tar.gz"
EOF

chmod +x /opt/backup.sh

# 添加定时任务
crontab -e
# 添加：0 2 * * * /opt/backup.sh
```

### 9. 故障排查

#### 9.1 服务无法启动

```bash
# 检查日志
sudo docker-compose logs mineru-service

# 检查端口占用
sudo netstat -tulpn | grep 8000

# 检查 GPU
nvidia-smi
```

#### 9.2 GPU 不可用

```bash
# 检查 NVIDIA 驱动
nvidia-smi

# 重启 Docker
sudo systemctl restart docker

# 重启容器
sudo docker-compose restart
```

#### 9.3 内存不足

```bash
# 检查内存使用
free -h

# 调整 swap
sudo fallocate -l 8G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

### 10. 更新和维护

#### 10.1 更新代码

```bash
cd /opt/mineru_service

# 停止服务
sudo docker-compose down

# 拉取最新代码
git pull

# 重新构建
sudo docker-compose build

# 启动服务
sudo docker-compose up -d
```

#### 10.2 定期维护

```bash
# 清理 Docker 缓存
sudo docker system prune -af

# 清理临时文件
sudo rm -rf /opt/mineru_service/data/temp/*

# 轮转日志
sudo logrotate /etc/logrotate.d/mineru
```

---

## 自动化部署脚本

创建 `deploy.sh`:

```bash
#!/bin/bash
set -e

echo "🚀 Starting MinerU Service deployment..."

# 1. 检查 GPU
if ! command -v nvidia-smi &> /dev/null; then
    echo "❌ NVIDIA GPU not found!"
    exit 1
fi

# 2. 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not installed!"
    exit 1
fi

# 3. 创建目录
mkdir -p data logs config

# 4. 配置环境变量
if [ ! -f .env ]; then
    cp .env.example .env
    echo "⚠️  Please edit .env file before continuing"
    exit 0
fi

# 5. 构建并启动
echo "📦 Building Docker image..."
docker-compose build

echo "🎬 Starting service..."
docker-compose up -d

# 6. 等待服务就绪
echo "⏳ Waiting for service to be ready..."
sleep 10

# 7. 健康检查
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ MinerU Service deployed successfully!"
    echo "📍 API Docs: http://localhost:8000/docs"
else
    echo "❌ Health check failed!"
    docker-compose logs
    exit 1
fi
```

使用方法：
```bash
chmod +x deploy.sh
./deploy.sh
```

---

部署完成后，记得在 Academic RAG 配置中更新远程解析服务地址！

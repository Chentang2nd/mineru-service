# MinerU 云端 PDF 解析服务

独立的 MinerU PDF 解析微服务，支持部署到 GPU 云服务器。

## 功能特性

- ✅ 高精度 PDF 解析（文本、表格、公式）
- ✅ GPU 加速处理
- ✅ RESTful API 接口
- ✅ 支持批量处理
- ✅ Docker 容器化部署
- ✅ 健康检查和监控

## 架构设计

```
Client (Academic RAG)
    ↓ HTTP POST /parse
MinerU Service (GPU Server)
    ↓ MinerU Parser
Parsed Result (Markdown + Metadata)
    ↓ HTTP Response
Client receives and processes
```

## 快速开始

### 1. 环境要求

- Python 3.9+
- CUDA 11.8+ (GPU 版本)
- Docker (可选，推荐)

### 2. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置

复制环境变量模板：
```bash
cp .env.example .env
```

编辑 `.env` 文件，配置：
- `MINERU_MODEL_PATH`: MinerU 模型路径
- `MAX_FILE_SIZE_MB`: 最大文件大小限制
- `ENABLE_GPU`: 是否启用 GPU

### 4. 启动服务

#### 方式 1: 直接运行
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

#### 方式 2: Docker 部署（推荐）
```bash
# 构建镜像
docker build -t mineru-service .

# 运行容器
docker run -d \
  --name mineru-service \
  --gpus all \
  -p 8000:8000 \
  -v ./data:/app/data \
  mineru-service
```

#### 方式 3: Docker Compose
```bash
docker-compose up -d
```

### 5. API 文档

启动后访问：http://your-server-ip:8000/docs

## API 接口

### POST /api/v1/parse

解析单个 PDF 文件

**请求：**
```bash
curl -X POST "http://localhost:8000/api/v1/parse" \
  -F "file=@document.pdf" \
  -F "extract_tables=true" \
  -F "extract_formulas=true"
```

**响应：**
```json
{
  "success": true,
  "file_name": "document.pdf",
  "markdown_content": "# Title\n\nContent...",
  "metadata": {
    "total_pages": 10,
    "tables_count": 3,
    "formulas_count": 5,
    "processing_time": 12.5
  },
  "tables": [...],
  "formulas": [...]
}
```

### POST /api/v1/parse/batch

批量解析多个 PDF 文件

**请求：**
```bash
curl -X POST "http://localhost:8000/api/v1/parse/batch" \
  -F "files=@doc1.pdf" \
  -F "files=@doc2.pdf" \
  -F "files=@doc3.pdf"
```

### GET /health

健康检查

**响应：**
```json
{
  "status": "healthy",
  "gpu_available": true,
  "gpu_name": "NVIDIA RTX 4090",
  "version": "1.0.0"
}
```

## 与 Academic RAG 集成

### 在 Academic RAG 中配置远程解析服务

编辑 `academic_rag/config/config.yaml`:

```yaml
pdf_parser:
  primary_engine: "remote"  # 使用远程解析器

  remote:
    url: "http://your-gpu-server:8000/api/v1/parse"
    timeout: 300
    api_key: "your-api-key"  # 可选
```

### Academic RAG 调用流程

```python
# 1. Academic RAG 上传 PDF 到 MinerU 服务
response = requests.post(
    "http://gpu-server:8000/api/v1/parse",
    files={"file": pdf_file},
    data={"extract_tables": True}
)

# 2. 获取解析结果
parsed_data = response.json()
markdown_content = parsed_data["markdown_content"]
tables = parsed_data["tables"]
formulas = parsed_data["formulas"]

# 3. 在本地进行分块
chunks = academic_chunker.chunk(markdown_content)

# 4. 向量化并存储
embeddings = embedder.embed(chunks)
vector_store.add(chunks, embeddings)
```

## 性能优化

### GPU 加速

确保 Docker 容器可以访问 GPU：
```bash
# 安装 NVIDIA Container Toolkit
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list

sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
sudo systemctl restart docker
```

### 批量处理

使用批量接口可以减少网络开销：
```python
# 批量解析 10 个文件
files = [("files", open(f"doc{i}.pdf", "rb")) for i in range(10)]
response = requests.post(
    "http://gpu-server:8000/api/v1/parse/batch",
    files=files
)
```

## 监控和日志

### 日志位置
- Docker: `docker logs mineru-service`
- 本地: `./logs/mineru_service.log`

### Prometheus 监控

访问 `/metrics` 端点获取监控指标：
```bash
curl http://localhost:8000/metrics
```

## 故障排查

### 常见问题

**Q: GPU 不可用？**
```bash
# 检查 GPU
nvidia-smi

# 检查 Docker GPU 支持
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

**Q: 内存不足？**
- 调整 `config/config.yaml` 中的 `max_workers`
- 减少批处理大小

**Q: 解析速度慢？**
- 确保 GPU 已启用
- 检查文件大小和复杂度
- 考虑并发处理

## 安全建议

- 使用 HTTPS（配置 Nginx 反向代理）
- 启用 API Key 认证
- 限制文件大小和请求频率
- 定期更新依赖包

## 许可证

MIT License

## 支持

如有问题，请提交 Issue 或联系技术支持。

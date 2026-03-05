# MinerU 服务与 Academic RAG 集成指南

本文档说明如何将云端部署的 MinerU 解析服务集成到 Academic RAG 系统中。

## 架构概览

```
┌─────────────────────────────────────┐
│     Academic RAG (本地/主服务器)    │
│                                     │
│  1. 用户上传 PDF                    │
│  2. 调用远程 MinerU API             │
│  3. 接收解析结果                    │
│  4. 本地分块、向量化、存储          │
│  5. 问答生成                        │
└──────────────┬──────────────────────┘
               │ HTTP API
               │ POST /api/v1/parse
               ↓
┌─────────────────────────────────────┐
│   MinerU Service (GPU 云服务器)     │
│                                     │
│  1. 接收 PDF 文件                   │
│  2. GPU 加速解析                    │
│  3. 提取文本/表格/公式              │
│  4. 返回 Markdown + 元数据          │
└─────────────────────────────────────┘
```

## 步骤 1：部署 MinerU 服务

### 1.1 上传代码到 GPU 云服务器

```bash
# 将 mineru_service 目录打包
cd D:\work\Claud
tar -czf mineru_service.tar.gz mineru_service/

# 上传到云服务器（示例使用 scp）
scp mineru_service.tar.gz user@your-gpu-server:/opt/

# 在云服务器上解压
ssh user@your-gpu-server
cd /opt
tar -xzf mineru_service.tar.gz
cd mineru_service
```

### 1.2 配置环境

```bash
# 复制环境变量
cp .env.example .env

# 编辑配置
nano .env
```

推荐配置：
```env
HOST=0.0.0.0
PORT=8000
MAX_FILE_SIZE_MB=200
MAX_BATCH_SIZE=20
ENABLE_GPU=true
LOG_LEVEL=INFO
```

### 1.3 启动服务

```bash
# 使用 Docker Compose（推荐）
docker-compose up -d

# 或使用直接运行
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 1.4 验证服务

```bash
# 健康检查
curl http://your-gpu-server:8000/health

# 预期响应：
# {
#   "status": "healthy",
#   "gpu_available": true,
#   "gpu_name": "NVIDIA RTX 4090",
#   "version": "1.0.0",
#   "uptime": 123.45
# }
```

## 步骤 2：配置 Academic RAG

### 2.1 更新配置文件

编辑 `D:\work\Claud\academic_rag\config\config.yaml`：

```yaml
# PDF解析配置
pdf_parser:
  primary_engine: "remote"  # 改为 remote

  # 远程解析服务配置
  remote:
    url: "http://your-gpu-server-ip:8000"  # 替换为实际 IP
    timeout: 300  # 5分钟超时
    api_key: ""  # 如果启用了认证，填入 API Key

    # 解析选项
    extract_tables: true
    extract_formulas: true
    extract_images: false
    language: "auto"  # auto/en/zh
```

### 2.2 测试连接

在 Academic RAG 项目中测试：

```python
from src.parser.pdf_parser import PDFParserFactory
from src.config import ConfigLoader

# 加载配置
config = ConfigLoader.load("config/config.yaml")

# 创建解析器
parser = PDFParserFactory.create_parser("remote", config.pdf_parser.remote)

# 检查服务可用性
if parser.is_available():
    print("✅ MinerU 服务连接成功！")
else:
    print("❌ 无法连接到 MinerU 服务")
```

## 步骤 3：使用流程

### 3.1 Web UI 上传流程

用户操作：
1. 访问 Academic RAG Web UI
2. 上传 PDF 文件
3. 系统自动调用云端 MinerU 解析
4. 解析完成后，本地进行分块和向量化
5. 开始问答

技术流程：
```python
# Academic RAG 内部流程

# 1. 接收用户上传的 PDF
uploaded_file = request.files['pdf']

# 2. 调用远程解析服务
parser = PDFParserFactory.create_parser("remote", config)
parsed_doc = parser.parse(uploaded_file.path)

# 3. 获取解析结果
markdown_content = parsed_doc.markdown  # Markdown 文本
tables = parsed_doc.tables  # 表格列表
formulas = parsed_doc.formulas  # 公式列表

# 4. 本地分块
chunker = AcademicChunker(config.chunker)
chunks = chunker.chunk(markdown_content)

# 5. 向量化
embedder = EmbeddingModel(config.embedder)
embeddings = embedder.embed([chunk.content for chunk in chunks])

# 6. 存储到向量数据库
vector_store.add(chunks, embeddings)
```

### 3.2 CLI 导入流程

```bash
# 在 Academic RAG 目录
cd D:\work\Claud\academic_rag

# 使用远程解析器导入 PDF
python main.py --mode ingest --pdf-dir data/raw_pdfs

# 系统会自动：
# 1. 将 PDF 上传到云端 MinerU 服务
# 2. 等待解析完成
# 3. 下载解析结果
# 4. 本地分块、向量化、存储
```

## 步骤 4：数据流详解

### 4.1 请求格式

Academic RAG → MinerU Service：

```http
POST http://your-gpu-server:8000/api/v1/parse
Content-Type: multipart/form-data

file: [binary PDF data]
extract_tables: true
extract_formulas: true
extract_images: false
language: auto
```

### 4.2 响应格式

MinerU Service → Academic RAG：

```json
{
  "success": true,
  "file_name": "paper.pdf",
  "markdown_content": "# Introduction\n\nThis paper presents...",
  "metadata": {
    "file_name": "paper.pdf",
    "total_pages": 12,
    "tables_count": 3,
    "formulas_count": 15,
    "images_count": 0,
    "processing_time": 23.5
  },
  "tables": [
    {
      "file": "table_1.md",
      "content": "| Header 1 | Header 2 |\n|----------|----------|..."
    }
  ],
  "formulas": [
    "$E = mc^2$",
    "$$\\int_0^\\infty e^{-x^2} dx$$"
  ],
  "images": []
}
```

### 4.3 本地处理流程

接收到解析结果后，Academic RAG 执行：

```python
# 1. 提取 Markdown 内容
markdown_text = response["markdown_content"]

# 2. 学术分块器处理
from src.chunker import AcademicChunker

chunker = AcademicChunker(config={
    "chunk_size": 800,
    "chunk_overlap": 150,
    "respect_structure": True
})

chunks = chunker.chunk(markdown_text)

# 3. 为每个 chunk 添加元数据
for i, chunk in enumerate(chunks):
    chunk.metadata.update({
        "source": "remote_mineru",
        "file_name": response["file_name"],
        "total_pages": response["metadata"]["total_pages"],
        "chunk_index": i,
        "parser": "MinerU (GPU)"
    })

# 4. 向量化
from src.embedder import EmbeddingModel

embedder = EmbeddingModel.get_instance()
embeddings = embedder.embed([c.content for c in chunks])

# 5. 存储
from src.storage import VectorStore

vector_store = VectorStore(config)
vector_store.add(
    documents=[c.content for c in chunks],
    embeddings=embeddings,
    metadatas=[c.metadata for c in chunks],
    ids=[c.id for c in chunks]
)
```

## 步骤 5：性能优化

### 5.1 批量上传

如果有多个 PDF 文件，使用批量接口：

```python
# Academic RAG 中批量解析
import requests

files = [
    ("files", open("doc1.pdf", "rb")),
    ("files", open("doc2.pdf", "rb")),
    ("files", open("doc3.pdf", "rb"))
]

response = requests.post(
    "http://your-gpu-server:8000/api/v1/parse/batch",
    files=files,
    data={
        "extract_tables": "true",
        "extract_formulas": "true"
    }
)

results = response.json()
print(f"成功: {results['successful']}, 失败: {results['failed']}")
```

### 5.2 并发处理

```python
from concurrent.futures import ThreadPoolExecutor
import requests

def parse_pdf(pdf_path):
    with open(pdf_path, "rb") as f:
        response = requests.post(
            "http://your-gpu-server:8000/api/v1/parse",
            files={"file": f},
            data={"extract_tables": "true"}
        )
    return response.json()

# 并发解析 10 个 PDF
pdf_files = [f"doc{i}.pdf" for i in range(10)]

with ThreadPoolExecutor(max_workers=5) as executor:
    results = list(executor.map(parse_pdf, pdf_files))
```

### 5.3 缓存策略

避免重复解析同一文件：

```python
import hashlib
import json
from pathlib import Path

# 计算文件哈希
def get_file_hash(pdf_path):
    with open(pdf_path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()

# 检查缓存
cache_dir = Path("data/parse_cache")
cache_dir.mkdir(exist_ok=True)

pdf_hash = get_file_hash(pdf_path)
cache_file = cache_dir / f"{pdf_hash}.json"

if cache_file.exists():
    # 使用缓存
    with open(cache_file, "r") as f:
        parsed_result = json.load(f)
else:
    # 调用远程解析
    parsed_result = parser.parse(pdf_path)
    # 保存缓存
    with open(cache_file, "w") as f:
        json.dump(parsed_result, f)
```

## 步骤 6：监控和调试

### 6.1 查看 MinerU 日志

```bash
# 云服务器上
cd /opt/mineru_service

# Docker 日志
docker-compose logs -f mineru-service

# 应用日志
tail -f logs/mineru_service.log
```

### 6.2 Academic RAG 日志

查看 `academic_rag/logs/` 目录下的日志文件：

```bash
# 查看解析日志
grep "远程解析" logs/academic_rag.log

# 查看错误
grep "ERROR" logs/academic_rag.log
```

### 6.3 性能监控

访问 MinerU 服务监控端点：

```bash
curl http://your-gpu-server:8000/metrics
```

返回示例：
```json
{
  "gpu_available": true,
  "gpu_utilization": 45,
  "gpu_memory_used": 8192,
  "gpu_memory_total": 24576,
  "uptime_seconds": 86400,
  "total_files_processed": 234,
  "total_pages_processed": 3456
}
```

## 步骤 7：故障处理

### 7.1 连接超时

如果遇到超时错误：

```yaml
# 增加超时时间
remote:
  timeout: 600  # 改为 10 分钟
```

### 7.2 GPU 内存不足

云服务器上调整：

```yaml
# config/config.yaml
performance:
  gpu_memory_limit: 0.6  # 降低到 60%
  max_workers: 2  # 减少并发
```

### 7.3 服务不可用

Academic RAG 会自动降级到本地解析器：

```yaml
# config.yaml
pdf_parser:
  primary_engine: "remote"
  fallback_engine: "pymupdf"  # 远程服务不可用时使用 PyMuPDF
```

## 步骤 8：成本优化

### 8.1 按需启动

不用时关闭 GPU 实例：

```bash
# 停止服务
docker-compose down

# 云服务商控制台：停止实例
```

### 8.2 选择合适的实例

- **开发测试**: T4 (8GB) - 约 $0.35/小时
- **生产环境**: A10 (24GB) - 约 $1.00/小时
- **高性能**: A100 (40GB) - 约 $2.50/小时

### 8.3 批量处理

集中时间批量处理，减少实例运行时间：

```bash
# 1. 收集所有 PDF
# 2. 启动 GPU 实例
# 3. 批量上传解析
# 4. 下载结果
# 5. 关闭实例
```

---

## 完整示例代码

### Academic RAG 中的集成代码

```python
# main.py 或 webui/app.py

from src.parser import PDFParserFactory
from src.chunker import AcademicChunker
from src.embedder import EmbeddingModel
from src.storage import VectorStore
from src.config import ConfigLoader

def ingest_with_remote_parser(pdf_path: str):
    """使用远程 MinerU 服务解析并导入 PDF"""

    # 1. 加载配置
    config = ConfigLoader.load("config/config.yaml")

    # 2. 创建远程解析器
    parser = PDFParserFactory.create_parser(
        engine="remote",
        config=config.pdf_parser.remote
    )

    # 3. 检查服务可用性
    if not parser.is_available():
        print("警告：MinerU 服务不可用，降级到本地解析器")
        parser = PDFParserFactory.create_parser("pymupdf")

    # 4. 解析 PDF
    print(f"正在解析: {pdf_path}")
    parsed_doc = parser.parse(pdf_path)
    print(f"解析完成: {parsed_doc.total_pages} 页")

    # 5. 分块
    chunker = AcademicChunker(config.chunker)
    chunks = chunker.chunk(parsed_doc.markdown)
    print(f"分块完成: {len(chunks)} 个块")

    # 6. 向量化
    embedder = EmbeddingModel.get_instance()
    embeddings = embedder.embed([c.content for c in chunks])
    print("向量化完成")

    # 7. 存储
    vector_store = VectorStore(config.vector_db)
    vector_store.add(
        documents=[c.content for c in chunks],
        embeddings=embeddings,
        metadatas=[c.metadata for c in chunks]
    )
    print("存储完成")

    return len(chunks)
```

---

## 总结

通过将 MinerU 部署到 GPU 云服务器，可以：

✅ **提升解析精度** - GPU 加速的 MinerU 比本地 PyMuPDF 更准确
✅ **保持本地轻量** - 本地只需处理分块和向量化
✅ **按需扩展** - 根据需要开关 GPU 实例，节约成本
✅ **统一架构** - 多个 RAG 实例可共享同一解析服务

现在你可以：
1. 部署 MinerU 服务到云端
2. 配置 Academic RAG 使用远程解析
3. 享受高精度 PDF 解析的同时节约本地资源！

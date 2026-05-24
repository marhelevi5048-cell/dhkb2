# 后端服务

基于 FastAPI + SQLAlchemy 2.x + PostgreSQL + MinIO 构建的文献资源库后端。

## 环境要求

- Python 3.11+
- PostgreSQL 16（或通过 docker-compose 启动）
- MinIO（或通过 docker-compose 启动）

## 快速启动

### 1. 复制并配置环境变量

```bash
cp .env.example .env
# 按实际环境修改 .env
```

### 2. 安装依赖

```bash
# 推荐使用 uv（速度更快）
pip install uv
uv sync

# 或使用 pip
pip install -e .
```

如果要启用本地中文 embedding 模型增强 RAG 检索，可额外安装：

```bash
uv sync --extra embeddings
```

### 3. 初始化数据库

确保 PostgreSQL 已启动，然后执行：

```bash
alembic upgrade head
```

### 4. 启动服务

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

访问 API 文档：http://localhost:8000/docs

## 项目结构

```
app/
├── api/v1/          # 路由层（health / documents / files / parsing）
├── core/            # 配置、日志、安全
├── db/              # 数据库会话与初始化
├── models/          # SQLAlchemy ORM 模型
├── schemas/         # Pydantic v2 Schema（Create/Update/Read 分离）
├── services/        # 业务服务层
├── repositories/    # 数据访问层
├── tasks/           # 后台任务占位
├── utils/           # 工具函数
└── main.py          # 应用入口
alembic/             # 数据库迁移脚本
```

## 主要 API

| 端点 | 说明 |
|------|------|
| `GET /api/v1/health` | 健康检查（DB + MinIO） |
| `POST /api/v1/documents/upload` | 上传文献（multipart/form-data） |
| `GET /api/v1/documents` | 文献分页列表 |
| `GET /api/v1/documents/stats` | 文献统计数据 |
| `GET /api/v1/documents/{id}` | 文献详情 |
| `PUT /api/v1/documents/{id}` | 更新元数据 |
| `DELETE /api/v1/documents/{id}` | 软删除 |
| `GET /api/v1/documents/{id}/preview-url` | 获取 MinIO presigned URL |
| `GET /api/v1/documents/{id}/parsing-tasks` | 解析任务列表 |
| `POST /api/v1/documents/{id}/parse` | 触发解析 |

## 数据库 Alembic 操作

```bash
# 生成新迁移
alembic revision --autogenerate -m "描述"

# 升级到最新
alembic upgrade head

# 回滚一步
alembic downgrade -1
```

## 本地 RAG 向量

系统默认使用内置 hash 向量，不需要外部 API key，也不需要下载模型。已解析文献的分块向量可以用下面命令回填：

```bash
uv run python scripts/build_local_vectors.py --backend hash
```

如果本机已经安装 `sentence-transformers`，并在 `.env` 中配置了本地模型：

```bash
LOCAL_EMBEDDING_BACKEND=sentence-transformers
LOCAL_EMBEDDING_MODEL=BAAI/bge-m3
```

就可以生成真正的 dense embedding：

```bash
uv run python scripts/build_local_vectors.py --backend all
```

推荐生成时会自动把关键词、知识图谱关系、hash 向量和 dense 向量合并排序；没有 dense 向量时会自动退回 hash 向量。

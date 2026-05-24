# 数字人文技术与工具知识库

> 当前阶段：文献资源库 + 知识抽取 + 工具选型推荐最小闭环

## 项目简介

本项目面向“数字人文技术与工具”教学和研究场景。系统先保存文献，再解析正文，从文献里抽取场景、理论、方法、技术、工具、对象等知识，最后根据用户输入的研究任务给出工具选型建议。

当前已形成一个最小闭环：

```text
上传文献
  ↓
保存原始文件
  ↓
解析正文
  ↓
文本切片
  ↓
抽取实体和关系
  ↓
知识图谱浏览
  ↓
工具选型推荐
```

## 技术栈

| 层次 | 技术 |
|------|------|
| 后端 | Python 3.11+, FastAPI, SQLAlchemy 2.x, Alembic, Pydantic v2 |
| 数据库 | PostgreSQL 16 |
| 文件存储 | MinIO |
| 文档解析 | PyMuPDF, python-docx |
| AI 预留 | LangChain |
| 前端 | Vue3, TypeScript, Vite, Ant Design Vue 4, Pinia |
| 基础设施 | Docker Compose |

## 目录结构

```
dh-knowledge-base/
├── backend/                  # FastAPI 后端
│   ├── app/
│   │   ├── api/v1/           # API 路由
│   │   ├── core/             # 配置、日志、安全
│   │   ├── db/               # 数据库会话
│   │   ├── models/           # SQLAlchemy ORM 模型
│   │   ├── schemas/          # Pydantic Schema
│   │   ├── services/         # 业务服务层
│   │   ├── repositories/     # 数据访问层
│   │   ├── tasks/            # 异步任务（预留）
│   │   ├── utils/            # 工具函数
│   │   └── main.py
│   ├── alembic/              # 数据库迁移
│   ├── pyproject.toml
│   ├── .env.example
│   └── Dockerfile
├── frontend/                 # Vue3 前端
│   ├── src/
│   │   ├── api/              # Axios 封装
│   │   ├── layouts/          # 页面布局
│   │   ├── router/           # 路由配置
│   │   ├── stores/           # Pinia 状态
│   │   ├── views/            # 页面组件
│   │   ├── components/       # 公共组件
│   │   └── types/            # TypeScript 类型
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── docker-compose.yml
├── .gitignore
└── README.md
```

## 快速启动

### 1. 启动基础设施（PostgreSQL + MinIO）

```bash
docker-compose up -d
```

访问 MinIO 控制台：http://localhost:9001  
用户名/密码：`minioadmin` / `minioadmin`

### 2. 启动后端

```bash
cd backend
cp .env.example .env
# 按需修改 .env

pip install uv
uv sync
# 或者: pip install -e .

# 初始化数据库
alembic upgrade head

# 启动服务
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端 API 文档：http://localhost:8000/docs

### 3. 启动前端

```bash
cd frontend
pnpm install
pnpm dev
```

前端地址：http://localhost:5173

## 环境变量

参见 [backend/.env.example](backend/.env.example)

## API 接口概览

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/v1/health | 健康检查 |
| POST | /api/v1/documents/upload | 上传文献 |
| GET | /api/v1/documents | 文献分页列表 |
| GET | /api/v1/documents/{id} | 文献详情 |
| PUT | /api/v1/documents/{id} | 更新元数据 |
| DELETE | /api/v1/documents/{id} | 软删除 |
| GET | /api/v1/documents/{id}/preview-url | 获取预览 URL |
| GET | /api/v1/documents/{id}/parsing-tasks | 解析任务列表 |
| POST | /api/v1/documents/{id}/parse | 触发解析 |
| GET | /api/v1/knowledge/entities | 知识实体列表 |
| GET | /api/v1/knowledge/relations | 实体关系列表 |
| GET | /api/v1/knowledge/documents/{id} | 某篇文献的切片、实体、关系 |
| POST | /api/v1/knowledge/recommendations | 生成工具选型推荐 |

知识本体模型说明见 [KNOWLEDGE_ONTOLOGY_MODEL.md](KNOWLEDGE_ONTOLOGY_MODEL.md)。

## 已完成功能

| 功能 | 状态 |
|---|---|
| 文献上传、去重、预览、列表、详情、编辑、删除 | 已完成 |
| PostgreSQL 元数据管理 | 已完成 |
| MinIO 文件存储 | 已完成 |
| PDF/DOCX/TXT/MD 正文解析 | 已完成 |
| 文本切片入库 | 已完成 |
| 数字人文实体抽取 | 已完成 |
| 实体关系构建 | 已完成 |
| 知识图谱浏览页 | 已完成 |
| 工具选型推荐页 | 已完成 |
| 扫描版 PDF OCR | 待做 |
| Neo4j 图数据库 | 待做 |
| RAG / GraphRAG | 待做 |

## 搜索记录

| 日期 | 来源 | 结论 |
|---|---|---|
| 2026-05-01 | skills.sh 搜索 | 未找到可直接套用的“数字人文工具选型推荐系统”技能，继续按项目文档自建闭环。 |
| 2026-05-01 | GitHub `knowledge-graph` / `knowledge-base` 主题 | 可参考知识库、知识图谱、RAG 项目的通用结构，但没有直接匹配本项目的教学型工具选型系统。 |
| 2026-05-01 | [`dh-tech/awesome-digital-humanities`](https://github.com/dh-tech/awesome-digital-humanities) | 可作为后续扩充数字人文工具词表的参考。 |
| 2026-05-01 | [Microsoft GraphRAG](https://microsoft.github.io/graphrag/) / [KG-RAG 示例](https://vectorinstitute.github.io/kg-rag/) | 后续可把当前 PostgreSQL 关系层升级为 Neo4j + RAG，但当前阶段先保留轻量实现。 |

## 后续扩展规划

### 第二阶段：文档解析与切片
- 接入 PyMuPDF、pdfplumber、Unstructured 提取文本
- LangChain TextSplitter 文档切片
- 生成 `document_chunks` 向量化存储

### 第三阶段：知识抽取
从文献中抽取以下知识实体：
- ResearchQuestion（研究问题）
- Scenario（研究场景）
- Theory（理论）
- Method（方法）
- Technology（技术）
- Tool（工具）
- DataObject（数据对象）
- Project（项目案例）
- Evidence（文献依据）

### 第四阶段：知识图谱
- 接入 Neo4j 构建文献/方法/工具知识图谱
- 方法—技术—工具关联图谱

### 第五阶段：GraphRAG + Agent
- 课程问答 Agent
- 学生课题方案设计 Agent
- 工具选型推荐 Agent
- 教师备课 Agent

## License

MIT

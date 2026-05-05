# 代码说明文档

本文档面向第一次接手本项目的开发者，解释当前文件夹里的代码如何组织、主要流程如何运行，以及后续修改时应该从哪里下手。

## 一、项目整体定位

本项目是一个“数字人文技术与工具知识库”原型系统，当前实现了从文献管理到知识抽取，再到工具选型推荐的最小闭环。

核心业务链路如下：

```text
上传文献
  -> 保存原始文件到 MinIO
  -> 保存文献和文件元数据到 PostgreSQL
  -> 解析 PDF/DOCX/TXT/MD 正文
  -> 文本切片
  -> 按数字人文词表抽取实体
  -> 按共现规则构建实体关系
  -> 在前端浏览文献、知识图谱和推荐结果
```

项目分为三个主要部分：

| 位置 | 作用 |
|---|---|
| `backend/` | FastAPI 后端，负责接口、数据库、文件存储、正文解析、知识抽取和推荐。 |
| `frontend/` | Vue3 前端，负责页面、表单、列表、详情、图谱和推荐交互。 |
| `docker-compose.yml` | 本地基础设施编排，包含 PostgreSQL、MinIO，并预留完整前后端容器启动方式。 |

## 二、根目录文件

| 文件 | 说明 |
|---|---|
| `README.md` | 项目总说明，包含启动方式、功能状态、API 概览和后续规划。 |
| `ARCHITECTURE.md` | 简版架构说明，列出核心模块职责和调用关系。 |
| `CONTEXT.md` | 当前开发上下文，记录项目阶段、关键决定和本地服务地址。 |
| `project-architecture-and-terms.md` | 更详细的项目架构、概念和术语说明。 |
| `docker-compose.yml` | PostgreSQL、MinIO、后端、前端的容器配置。默认只启动基础设施；完整前后端容器走 `full` profile。 |
| `数字人文技术与工具选型方案推荐系统研究设计20260324.docx` | 项目研究设计文档，是业务背景材料。 |

## 三、后端代码结构

后端位于 `backend/`，使用 Python、FastAPI、SQLAlchemy Async、Alembic 和 Pydantic。

### 1. 后端入口

| 文件 | 说明 |
|---|---|
| `backend/app/main.py` | 创建 FastAPI 应用，配置 CORS，注册 `/api/v1` 路由；启动时初始化日志和 MinIO bucket。 |
| `backend/app/api/v1/__init__.py` | 汇总并注册 v1 接口模块。 |
| `backend/app/core/config.py` | 读取环境变量，拼接 `DATABASE_URL`，定义 MinIO、上传限制、允许扩展名等配置。 |
| `backend/app/core/logging.py` | 日志配置。 |
| `backend/app/core/security.py` | 安全相关预留代码。 |

应用启动后，主要接口统一挂在：

```text
/api/v1
```

接口文档默认在：

```text
http://localhost:8000/docs
```

如果本地后端跑在 `8001`，则是：

```text
http://127.0.0.1:8001/docs
```

### 2. API 层

API 层只负责接收请求、校验参数、调用 service 或 repository，并返回统一响应。

| 文件 | 主要职责 |
|---|---|
| `backend/app/api/v1/health.py` | 健康检查接口。 |
| `backend/app/api/v1/documents.py` | 文献上传、列表、统计、详情、更新、删除、预览 URL、解析任务查询。 |
| `backend/app/api/v1/parsing.py` | 触发文献解析。 |
| `backend/app/api/v1/files.py` | 文件相关接口预留。 |
| `backend/app/api/v1/knowledge.py` | 知识实体列表、关系列表、单篇文献知识结果、工具推荐接口。 |

典型调用路径：

```text
前端页面
  -> frontend/src/api/*.ts
  -> backend/app/api/v1/*.py
  -> service
  -> repository
  -> PostgreSQL / MinIO
```

### 3. Service 层

Service 层是业务逻辑核心。

| 文件 | 说明 |
|---|---|
| `backend/app/services/document_service.py` | 文献上传、去重、元数据保存、详情、更新、软删除、预览 URL、统计。 |
| `backend/app/services/minio_service.py` | MinIO bucket 初始化、文件上传、读取对象、生成预签名 URL。 |
| `backend/app/services/parsing_service.py` | 解析总调度：读取 MinIO 文件、提取正文、切片、清旧结果、抽取实体、写入关系、更新任务状态。 |
| `backend/app/services/text_extraction_service.py` | 根据扩展名解析正文：PDF 用 PyMuPDF，DOCX 用 python-docx，TXT/MD 直接按 UTF-8 读取。 |
| `backend/app/services/chunking_service.py` | 将正文按固定长度切片，默认 `chunk_size=1200`、`chunk_overlap=120`。 |
| `backend/app/services/knowledge_lexicon.py` | 数字人文实体词表，包括场景、理论、方法、技术、工具、数据对象。 |
| `backend/app/services/knowledge_extraction_service.py` | 基于词表做确定性实体抽取，并按同一切片内共现生成关系。 |
| `backend/app/services/recommendation_service.py` | 根据用户问题、约束条件、实体关系和文献证据生成工具选型推荐。 |
| `backend/app/services/langchain_service.py` | LangChain / 大模型能力预留。 |

### 4. Repository 层

Repository 层封装数据库读写，避免 API 和 Service 直接散落 SQL 查询。

| 文件 | 说明 |
|---|---|
| `backend/app/repositories/document_repository.py` | 文献表、解析任务表的增删改查、分页筛选和详情查询。 |
| `backend/app/repositories/file_repository.py` | 文件对象记录的创建和查询。 |
| `backend/app/repositories/knowledge_repository.py` | 文本切片、实体、提及、关系的写入与查询；提供推荐所需的图谱数据。 |

### 5. Model 层

SQLAlchemy ORM 模型对应 PostgreSQL 表。

| 模型文件 | 表 | 说明 |
|---|---|---|
| `document.py` | `documents` | 文献元数据、分类、语言、状态、文件关联、软删除时间。 |
| `file_object.py` | `file_objects` | MinIO 对象信息、原始文件名、大小、hash、扩展名。 |
| `parsing_task.py` | `parsing_tasks` | 文献解析任务状态、进度、结果和错误信息。 |
| `document_chunk.py` | `document_chunks` | 解析后的文本切片，记录页码、正文、字数和切片位置。 |
| `knowledge_entity.py` | `knowledge_entities` | 知识实体，按 `entity_type + name` 唯一。 |
| `document_entity_mention.py` | `document_entity_mentions` | 某实体在某篇文献、某个切片中的出现记录。 |
| `knowledge_relation.py` | `knowledge_relations` | 实体之间的关系，保留来源文献、切片、权重和证据文本。 |

### 6. Schema 层

`backend/app/schemas/` 存放 Pydantic 模型，负责接口输入输出格式。

| 文件 | 说明 |
|---|---|
| `common.py` | 通用响应结构 `ApiResponse`、分页结构 `PageResult`。 |
| `document.py` | 文献上传、列表、详情、更新相关 schema。 |
| `file_object.py` | 文件对象输出 schema。 |
| `parsing_task.py` | 解析任务输出 schema。 |
| `knowledge.py` | 知识实体、关系、单文献知识结果、推荐请求和推荐响应 schema。 |

### 7. 数据库迁移

| 文件 | 说明 |
|---|---|
| `backend/alembic/env.py` | Alembic 迁移环境配置。 |
| `backend/alembic/versions/001_initial_schema.py` | 初始表结构。 |
| `backend/alembic/versions/002_knowledge_graph.py` | 知识图谱相关表结构。 |

常用迁移命令：

```bash
cd backend
alembic upgrade head
```

## 四、核心后端流程

### 1. 上传文献

入口：

```text
POST /api/v1/documents/upload
```

对应代码：

```text
backend/app/api/v1/documents.py
backend/app/services/document_service.py
```

流程：

```text
校验扩展名和文件大小
  -> 读取文件内容
  -> 计算 SHA-256
  -> 用 hash 检查是否重复
  -> 生成 MinIO object_name
  -> 上传到 MinIO
  -> 写入 file_objects
  -> 写入 documents
  -> 创建 pending 状态 parsing_task
```

如果文件 hash 已存在，接口会直接返回已有文献记录，并标记 `duplicated=true`。

### 2. 预览文献

入口：

```text
GET /api/v1/documents/{id}/preview-url
```

后端通过 MinIO 生成临时访问 URL，前端用 `PdfPreview.vue` 展示。当前预览主要面向 PDF。

### 3. 触发解析

入口：

```text
POST /api/v1/documents/{id}/parse
```

核心代码：

```text
backend/app/services/parsing_service.py
```

解析允许的文献状态：

```text
uploaded
parse_failed
```

流程：

```text
更新 parsing_task 为 running
  -> 更新 document.status 为 parsing
  -> 从 MinIO 读取原始文件
  -> 提取正文
  -> 文本切片
  -> 清理该文献旧的切片、实体提及和关系
  -> 创建 document_chunks
  -> 从切片中抽取实体 mention
  -> get_or_create 全局 knowledge_entities
  -> 创建 document_entity_mentions
  -> 根据共现规则创建 knowledge_relations
  -> parsing_task 标记 success
  -> document.status 标记 parsed
```

如果解析失败，会：

```text
回滚当前事务
  -> parsing_task 标记 failed
  -> document.status 标记 parse_failed
  -> 返回 400，并带错误原因
```

扫描版 PDF 如果没有可提取文字，会返回：

```text
PDF 未提取到文字，可能是扫描版文件，需要先做 OCR
```

### 4. 正文解析

代码位置：

```text
backend/app/services/text_extraction_service.py
```

当前支持：

| 文件类型 | 解析方式 |
|---|---|
| `pdf` | PyMuPDF，逐页 `page.get_text("text")`。 |
| `docx` | python-docx，读取段落和表格单元格。 |
| `txt` / `md` | 直接按 `utf-8-sig` 解码。 |

注意：`doc` 扩展名在上传白名单中，但正文解析服务目前没有实现 `.doc` 解析，会在解析阶段报“不支持解析”。

### 5. 文本切片

代码位置：

```text
backend/app/services/chunking_service.py
```

默认参数：

```text
chunk_size = 1200
chunk_overlap = 120
```

切片结果写入 `document_chunks`，包含：

```text
chunk_index
page_number
content
token_count
metadata.start
metadata.end
```

这里的 `token_count` 实际是字符长度，不是真正的 tokenizer token 数。

### 6. 知识抽取

词表位置：

```text
backend/app/services/knowledge_lexicon.py
```

抽取逻辑：

```text
遍历每个 chunk
  -> 遍历词表里的每个实体及别名
  -> 用 lower().count() 做精确子串计数
  -> 命中则生成 mention
  -> 根据同一 chunk 中不同类型实体的共现生成 relation
```

当前实体类型：

| 类型 | 含义 |
|---|---|
| `scenario` | 数字人文场景，如古籍整理、历史地图、文化遗产。 |
| `theory` | 理论，如媒介理论、叙事理论、空间理论。 |
| `method` | 方法，如文本挖掘、主题模型、社会网络分析。 |
| `technology` | 技术，如 OCR、NLP、GIS、RAG。 |
| `tool` | 工具，如 Gephi、QGIS、Voyant Tools、OpenRefine。 |
| `data_object` | 数据对象，如文本、图像、地图、档案、表格。 |

当前关系规则：

| 来源类型 | 目标类型 | 关系 |
|---|---|---|
| `scenario` | `method` | `applies_method` |
| `theory` | `method` | `supports_method` |
| `method` | `technology` | `uses_technology` |
| `method` | `tool` | `uses_tool` |
| `technology` | `tool` | `implemented_by` |
| `data_object` | `method` | `analyzed_by` |

这套抽取方式是确定性的，优点是可解释、可复查；缺点是召回依赖词表，无法理解未收录的同义表达。

### 7. 工具选型推荐

入口：

```text
POST /api/v1/knowledge/recommendations
```

代码位置：

```text
backend/app/services/recommendation_service.py
```

推荐逻辑大致为：

```text
读取所有实体、关系、实体频次和实体对应文献
  -> 用同一套词表解析用户问题和约束
  -> 对 method 实体打分
  -> 如果用户问题命中场景或数据对象，提升相关 method 分数
  -> 如果 method 已连接 technology/tool，继续加分
  -> 根据约束调整工具分数
  -> 返回 top_k 个推荐方案和证据文献
```

当前约束识别包括：

| 用户约束关键词 | 加分条件 |
|---|---|
| `开源` / `open source` | 工具 metadata 中 `open_source=true`。 |
| `不会编程` / `不编程` / `低代码` | 工具 metadata 中 `programming_required=false`。 |
| `简单` / `入门` / `学习曲线低` | 工具 metadata 中 `learning_curve=low`。 |

推荐结果不是大模型生成，而是基于已解析文献里的实体、关系和词表 metadata 计算出来的。

## 五、前端代码结构

前端位于 `frontend/`，使用 Vue3、TypeScript、Vite、Ant Design Vue、Pinia。

### 1. 入口与布局

| 文件 | 说明 |
|---|---|
| `frontend/src/main.ts` | 创建 Vue 应用，注册 Pinia、Router、Ant Design Vue。 |
| `frontend/src/App.vue` | 应用根组件。 |
| `frontend/src/layouts/BasicLayout.vue` | 主布局：左侧导航、顶部标题、内容区 `RouterView`。 |
| `frontend/src/router/index.ts` | 路由配置。 |

当前路由：

| 路径 | 页面 |
|---|---|
| `/` | 平台总览 |
| `/documents` | 文献列表 |
| `/documents/upload` | 文献上传 |
| `/documents/:id` | 文献详情 |
| `/parsing/tasks` | 解析任务 |
| `/knowledge` | 知识图谱 |
| `/recommendation` | 工具选型推荐 |
| `/system` | 系统信息 |

### 2. 前端 API 封装

| 文件 | 说明 |
|---|---|
| `frontend/src/api/request.ts` | Axios 实例、基础路径、错误处理、通用 `get/post/put/del/upload` 方法。 |
| `frontend/src/api/document.ts` | 文献相关接口封装。 |
| `frontend/src/api/knowledge.ts` | 知识图谱和推荐相关接口封装。 |

页面不直接写 URL，而是调用 `documentApi`、`knowledgeApi`。

### 3. 页面组件

| 文件 | 说明 |
|---|---|
| `frontend/src/views/dashboard/Dashboard.vue` | 总览页，展示文献数量、已解析数量、文件数量等统计。 |
| `frontend/src/views/documents/DocumentUpload.vue` | 文献上传页，收集文件和元数据。 |
| `frontend/src/views/documents/DocumentList.vue` | 文献列表页，支持筛选、分页、查看详情。 |
| `frontend/src/views/documents/DocumentDetail.vue` | 文献详情页，包含基本信息、文件信息、解析任务、切片、实体、关系、预览、编辑、删除、触发解析。 |
| `frontend/src/views/parsing/ParsingTaskList.vue` | 解析任务列表页。 |
| `frontend/src/views/knowledge/KnowledgeGraph.vue` | 知识实体和关系浏览页。 |
| `frontend/src/views/recommendation/Recommendation.vue` | 工具选型推荐页。 |
| `frontend/src/views/system/SystemInfo.vue` | 系统信息页。 |

### 4. 公共组件和类型

| 文件 | 说明 |
|---|---|
| `frontend/src/components/FileUpload.vue` | 文件上传组件。 |
| `frontend/src/components/StatusTag.vue` | 文献和任务状态标签。 |
| `frontend/src/components/PdfPreview.vue` | PDF 预览组件。 |
| `frontend/src/types/document.ts` | 文献、文件、任务、统计相关 TypeScript 类型。 |
| `frontend/src/types/knowledge.ts` | 实体、关系、文献知识结果、推荐相关 TypeScript 类型。 |
| `frontend/src/utils/labels.ts` | 文献类型、语言、状态、实体类型、关系类型等显示文案映射。 |
| `frontend/src/stores/document.ts` | 文献状态管理预留或局部封装。 |

## 六、数据库与存储设计

### 1. PostgreSQL

PostgreSQL 存结构化数据：

```text
documents
file_objects
parsing_tasks
document_chunks
knowledge_entities
document_entity_mentions
knowledge_relations
```

其中：

```text
documents.file_id -> file_objects.id
parsing_tasks.document_id -> documents.id
document_chunks.document_id -> documents.id
document_entity_mentions.document_id -> documents.id
document_entity_mentions.entity_id -> knowledge_entities.id
knowledge_relations.source_entity_id -> knowledge_entities.id
knowledge_relations.target_entity_id -> knowledge_entities.id
knowledge_relations.document_id -> documents.id
knowledge_relations.chunk_id -> document_chunks.id
```

### 2. MinIO

MinIO 存原始上传文件。数据库只保存对象信息：

```text
bucket
object_name
original_filename
content_type
file_size
etag
content_hash
extension
```

预览时，后端不会直接把文件内容转发给前端，而是生成 MinIO 预签名 URL。

## 七、本地运行方式

### 1. 启动基础设施

```bash
docker-compose up -d
```

这会启动：

```text
PostgreSQL: localhost:5432
MinIO API: localhost:9000
MinIO 控制台: localhost:9001
```

MinIO 默认账号密码：

```text
minioadmin / minioadmin
```

### 2. 启动后端

```bash
cd backend
uv sync
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

如果 `8000` 被占用，可以换成：

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

### 3. 启动前端

```bash
cd frontend
pnpm install
pnpm dev
```

默认地址：

```text
http://localhost:5173
```

如果端口被占用，Vite 会自动使用下一个可用端口。

## 八、常见修改入口

### 1. 增加新的文件类型解析

修改：

```text
backend/app/services/text_extraction_service.py
backend/app/core/config.py
```

如果只是允许上传，需要改 `ALLOWED_EXTENSIONS`；如果要真正解析，还要在 `extract_pages()` 中增加对应分支。

### 2. 增加新的数字人文工具或方法

修改：

```text
backend/app/services/knowledge_lexicon.py
```

例如增加工具时，建议同时补充：

```text
aliases
metadata.open_source
metadata.programming_required
metadata.learning_curve
```

这样推荐服务才能识别“开源”“不会编程”“入门”等约束。

### 3. 修改实体关系规则

修改：

```text
backend/app/services/knowledge_extraction_service.py
```

当前关系规则写在 `_build_relations()` 的 `specs` 列表中。

### 4. 修改推荐策略

修改：

```text
backend/app/services/recommendation_service.py
```

重点关注：

```text
method_scores
method_technologies
method_tools
_constraint_score()
```

### 5. 增加新页面

通常需要修改：

```text
frontend/src/router/index.ts
frontend/src/layouts/BasicLayout.vue
frontend/src/views/...
frontend/src/api/...
frontend/src/types/...
```

## 九、当前实现的限制

| 限制 | 说明 |
|---|---|
| 词表抽取不是语义理解 | 当前只做精确/别名匹配，未使用大模型或嵌入模型。 |
| `token_count` 是字符数 | 切片服务没有接入真正 tokenizer。 |
| 扫描版 PDF 不支持 OCR | 如果 PDF 无文本层，解析会失败并提示需要 OCR。 |
| `.doc` 上传被允许但解析未实现 | 当前正文解析只支持 `pdf/docx/txt/md`。 |
| 推荐依赖已解析文献 | 如果知识库里没有足够解析结果，推荐会很少或为空。 |
| Neo4j / RAG / GraphRAG 尚未接入 | 当前图谱存在 PostgreSQL 表中。 |

## 十、理解代码的推荐阅读顺序

如果想快速看懂项目，建议按这个顺序读：

```text
README.md
  -> ARCHITECTURE.md
  -> backend/app/main.py
  -> backend/app/api/v1/documents.py
  -> backend/app/services/document_service.py
  -> backend/app/services/parsing_service.py
  -> backend/app/services/knowledge_extraction_service.py
  -> backend/app/services/recommendation_service.py
  -> frontend/src/router/index.ts
  -> frontend/src/layouts/BasicLayout.vue
  -> frontend/src/views/documents/DocumentDetail.vue
  -> frontend/src/views/knowledge/KnowledgeGraph.vue
  -> frontend/src/views/recommendation/Recommendation.vue
```

这样能先理解“系统做什么”，再理解“数据怎么流动”，最后理解“页面怎么调用接口”。

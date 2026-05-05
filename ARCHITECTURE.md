# 项目架构

## 模块职责

| 文件/目录 | 职责 |
|---|---|
| `backend/app/main.py` | 后端入口，注册接口和启动时初始化 MinIO。 |
| `backend/app/api/v1/documents.py` | 文献上传、列表、详情、编辑、删除、预览。 |
| `backend/app/api/v1/parsing.py` | 触发文献解析。 |
| `backend/app/api/v1/knowledge.py` | 知识实体、关系、文献解析结果、推荐接口。 |
| `backend/app/services/parsing_service.py` | 串联读取文件、正文解析、切片、实体抽取、关系构建。 |
| `backend/app/services/text_extraction_service.py` | 从 PDF、DOCX、TXT、MD 提取文本。 |
| `backend/app/services/chunking_service.py` | 把长文本切成可检索片段。 |
| `backend/app/services/knowledge_extraction_service.py` | 按词表抽取实体并生成关系。 |
| `backend/app/services/recommendation_service.py` | 根据实体关系和用户约束生成工具选型推荐。 |
| `backend/app/services/knowledge_lexicon.py` | 数字人文场景、方法、技术、工具、对象词表。 |
| `backend/app/models/*` | PostgreSQL 表模型。 |
| `backend/alembic/versions/*` | 数据库迁移脚本。 |
| `frontend/src/views/documents/*` | 文献上传、列表、详情页面。 |
| `frontend/src/views/knowledge/KnowledgeGraph.vue` | 知识实体和关系浏览页面。 |
| `frontend/src/views/recommendation/Recommendation.vue` | 工具选型推荐页面。 |
| `frontend/src/api/*` | 前端请求封装。 |

## 调用关系

```text
前端页面
  ↓
frontend/src/api
  ↓
FastAPI 接口
  ↓
Service 业务流程
  ↓
Repository 数据读写
  ↓
PostgreSQL / MinIO
```

解析流程：

```text
MinIO 原始文件
  ↓
正文解析
  ↓
文本切片
  ↓
实体抽取
  ↓
关系构建
  ↓
文献详情 / 知识图谱 / 推荐系统
```

## 关键设计决定

| 决定 | 原因 |
|---|---|
| 先用 PostgreSQL 存实体和关系 | 当前项目已有数据库，先把闭环跑通，避免过早引入 Neo4j。 |
| 先用词表抽取 | 结果可解释、可复查，适合课堂和研究原型。 |
| 推荐只基于已解析文献 | 避免凭空生成方案，推荐必须能回到文献证据。 |
| 解析失败直接暴露原因 | 扫描版 PDF 等问题需要明确提示，不做假成功。 |

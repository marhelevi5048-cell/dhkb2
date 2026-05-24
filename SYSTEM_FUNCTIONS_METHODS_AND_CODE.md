# 数字人文技术与工具选型推荐系统说明

本文档用于说明本系统每个部分的功能和作用，并介绍项目采用的方法、技术路线和主要代码位置。它面向需要理解、展示或继续开发本项目的人。

## 一、系统整体功能

本系统的目标是：把数字人文相关文献整理成可查询、可追溯、可推理的知识库，并根据用户输入的研究任务生成技术与工具选型方案。

系统不是单纯保存 PDF，也不是只做一个普通推荐列表。它的核心流程是：

```text
上传文献
  -> 自动识别文献元数据
  -> 保存原文和文献记录
  -> 解析正文
  -> 文本切片
  -> 抽取数字人文实体和关系
  -> 生成每篇论文的局部知识图谱
  -> 汇总为总知识图谱
  -> 根据用户需求进行图谱推理
  -> 生成工具选型方案
```

也就是说，推荐结果不是凭空生成的，而是来自已经解析的文献、知识图谱中的实体关系，以及预置的数字人文案例资料。

## 二、系统各部分功能与作用

### 1. 文献上传与管理

这一部分负责把 PDF、DOCX、TXT、MD 等文献导入系统，并保存文献的基本信息。

主要功能包括：

| 功能 | 作用 |
|---|---|
| 上传文献 | 把本地文献上传到系统中，作为后续解析和知识抽取的数据来源。 |
| 文件去重 | 通过 SHA-256 判断文件是否重复，避免同一篇文献反复入库。 |
| 元数据编辑 | 可以查看和修改标题、作者、机构、关键词、来源等信息。 |
| 文献列表 | 查看系统中已有文献，了解哪些文献已经解析完成。 |
| 文献详情 | 查看单篇文献的元数据、解析任务、抽取出的知识。 |
| 文献预览 | 对 PDF 生成预览链接，方便核对原文。 |

相关代码：

```text
backend/app/api/v1/documents.py
backend/app/services/document_service.py
backend/app/repositories/document_repository.py
frontend/src/views/documents/DocumentUpload.vue
frontend/src/views/documents/DocumentList.vue
frontend/src/views/documents/DocumentDetail.vue
```

### 2. 元数据自动识别

上传文献时，系统会尝试自动识别标题、作者、机构、关键词等信息。这个功能的作用是减少人工录入，让用户上传文献后能更快进入解析和知识抽取。

当前识别逻辑主要综合三类信息：

```text
PDF / DOCX 内部元数据
  + 正文首页的标题、作者、机构、关键词线索
  + 文件名中的标题和作者线索
```

因为中文学术论文、CNKI 文件名、扫描版 PDF 的格式差异很大，所以系统采用的是规则和启发式方法，而不是简单地只读文件名。比如作者识别会尽量避免把机构、摘要内容、正文短语误识别为作者。

相关代码：

```text
backend/app/services/metadata_extraction_service.py
frontend/src/views/documents/DocumentUpload.vue
```

### 3. 正文解析与文本切片

文献进入系统后，需要把 PDF 或 DOCX 中的正文提取出来。只有提取到正文，系统才能继续做知识抽取。

正文解析支持：

| 文件类型 | 解析方式 |
---|---|
| PDF | 使用 PyMuPDF 提取文本层 |
| DOCX | 使用 python-docx 提取段落文本 |
| TXT / MD | 按文本文件读取 |

解析完成后，系统会把长文本切成较短的文本片段。这样做有两个作用：

1. 让知识抽取更稳定，不需要一次处理整篇长文。
2. 保留实体和关系出现的位置，便于追溯到具体文献片段。

相关代码：

```text
backend/app/services/text_extraction_service.py
backend/app/services/chunking_service.py
backend/app/services/parsing_service.py
backend/app/models/document_chunk.py
```

### 4. 知识抽取

知识抽取是系统的核心部分。它会从文献切片中识别数字人文相关概念，并把这些概念保存为知识实体。

当前知识模型已经从原来的“问题、场景、方法、技术、工具”扩展为分层本体。它会先区分研究场景和研究任务，再区分研究对象、数据来源、方法门类、具体方法、技术、工具和成果。

| 实体类型 | 示例 | 作用 |
|---|---|---|
| 研究场景 scenario | 古籍整理、历史地图、文化遗产 | 表示技术应用在哪类数字人文场景。 |
| 研究任务 task | 文本转写、实体标注、关系建模 | 表示具体要完成什么工作。 |
| 研究问题 problem | 关系发现、主题演化、空间定位 | 表示研究想解决什么问题。 |
| 研究对象 data_object | 人物、地点、图像、档案、文本 | 表示研究对象是什么。 |
| 数据来源 data_source | 学术论文、历史档案、古籍文本 | 表示材料从哪里来。 |
| 理论 theory | 协作学习、知识组织 | 表示研究背后的理论或思想。 |
| 方法门类 method_family | 文本分析、网络分析、空间人文分析 | 表示上位方法类别。 |
| 具体方法 method | 知识图谱、社会网络分析、主题模型 | 表示可执行的研究方法。 |
| 技术 technology | NLP、GIS、图数据库、OCR | 表示支撑方法的技术手段。 |
| 工具 tool | Gephi、Neo4j、QGIS、Voyant Tools | 表示可以实际使用的软件或平台。 |
| 流程步骤 process_step | 材料整理、实体抽取、证据回溯 | 表示方案执行过程。 |
| 成果 outcome | 可视化、数据库、平台、地图 | 表示最终可能形成的成果形态。 |
| 约束 constraint | 开源优先、低代码、学习曲线低 | 表示影响推荐的限制条件。 |

知识抽取采用“词表 + 本体关系 + 共现规则”的轻量方法。它的优点是结果可控、可解释，适合当前课程项目和原型系统。

详细本体模型见 [KNOWLEDGE_ONTOLOGY_MODEL.md](KNOWLEDGE_ONTOLOGY_MODEL.md)。

相关代码：

```text
backend/app/services/knowledge_lexicon.py
backend/app/services/knowledge_ontology.py
backend/app/services/knowledge_extraction_service.py
backend/app/services/parsing_service.py
backend/app/models/knowledge_entity.py
backend/app/models/document_entity_mention.py
backend/app/models/knowledge_relation.py
```

### 5. 每篇论文的局部知识图谱

系统会为每篇已解析论文保存实体提及和关系。数据库里不是为每篇论文单独建一个完全独立的图数据库，而是在关系表里记录 `document_id` 和 `chunk_id`。

这样可以做到两件事：

1. 从总知识图谱中追溯某条关系来自哪篇论文。
2. 在前端选择某篇论文时，只显示这篇论文内部抽取出的实体和关系，形成“论文局部图谱”。

相关接口：

```text
GET /api/v1/knowledge/documents/{document_id}
```

相关代码：

```text
backend/app/api/v1/knowledge.py
backend/app/repositories/knowledge_repository.py
frontend/src/views/knowledge/KnowledgeGraph.vue
```

### 6. 总知识图谱

总知识图谱把所有论文中的实体和关系汇总起来，用来观察整个文献库中的数字人文知识结构。

总图谱的作用包括：

| 作用 | 说明 |
|---|---|
| 看研究热点 | 哪些方法、工具、对象出现频次更高。 |
| 看技术路线 | 某个方法通常连接哪些技术和工具。 |
| 看推荐依据 | 推荐方案为什么会选择某个方法或工具。 |
| 看文献来源 | 可以追溯到具体论文和证据片段。 |

前端使用 ECharts 的 `graph + force` 布局生成力导向图。节点颜色表示实体类型，节点大小表示出现频次，连线粗细表示关系权重。

相关代码：

```text
frontend/src/views/knowledge/KnowledgeGraph.vue
frontend/src/types/knowledge.ts
frontend/src/api/knowledge.ts
```

### 7. 工具选型推荐

工具选型推荐根据用户输入的研究任务和限制条件，自动给出适合的数字人文方法、技术和工具。

例如用户输入：

```text
我想做历史人物关系研究，并把人物关系可视化。
限制条件：优先开源，不希望写太多代码，学习曲线低。
```

系统会先识别需求中的实体，例如：

```text
人物
关系发现
可视化
```

然后在知识图谱中寻找相关路径：

```text
人物 / 关系发现
  -> 知识图谱 / 社会网络分析
  -> 图数据库 / 网络分析
  -> Gephi / Cytoscape / Neo4j
```

推荐结果会同时考虑：

| 因素 | 说明 |
|---|---|
| 需求匹配 | 用户问题中提到的对象、问题、方法、工具是否命中图谱实体。 |
| 图谱关系 | 命中的实体是否能连接到方法、技术和工具。 |
| 文献证据 | 这些方法和工具是否在本地文献中出现过。 |
| 约束条件 | 是否开源、是否需要编程、学习曲线是否较低。 |
| 路径完整度 | 是否形成了“方法 -> 技术 -> 工具”的可执行路径。 |

相关代码：

```text
backend/app/services/recommendation_service.py
backend/app/schemas/knowledge.py
frontend/src/views/recommendation/Recommendation.vue
```

### 8. 完整方案生成

推荐页不仅能显示工具路径，还可以生成一段完整、可读的方案说明。它会把图谱推荐结果整理成自然语言，而不是只显示技术术语。

如果已经在“模型接入”页配置了外接大模型，完整方案会采用混合生成方式：

```text
知识图谱推荐路径
  + 本地 RAG 文献证据
  + 线上数字人文案例
  + 外接大模型组织文本
```

也就是说，RAG 和图谱负责提供依据，大模型负责把依据整理成更自然、更具体的方案文本。如果外接模型没有配置，或者调用失败，系统会自动回退到本地模板生成，不影响基本使用。

方案内容包括：

```text
方案说明
推荐做法
可以参考的线上案例
参考文献
使用时需要注意的地方
基于图谱的推理过程
```

其中“基于图谱的推理过程”会解释：

1. 系统从需求中识别了哪些图谱节点。
2. 这些节点为什么连接到某个方法。
3. 这个方法又连接到哪些技术和工具。
4. 哪些本地文献和线上案例支持这个判断。
5. 最后为什么形成当前推荐。

相关代码：

```text
backend/app/services/solution_agent_service.py
backend/app/services/llm_client_service.py
backend/app/services/llm_solution_service.py
backend/app/services/online_case_service.py
backend/app/api/v1/knowledge.py
frontend/src/views/recommendation/Recommendation.vue
```

### 9. 线上数字人文案例库

系统内置了一批数字人文案例，用来辅助推荐方案。例如：

```text
Linked Jazz
Old Bailey Online
Transcribe Bentham
ORBIS
Recogito / Pelagios
数字敦煌
CBDB
```

这些案例不是替代本地文献，而是作为“成熟项目参照”。当用户的需求与某类方法、对象或技术相近时，系统会把相关案例放入完整方案中，并以超链接形式展示。

相关代码：

```text
backend/app/services/online_case_service.py
frontend/src/views/recommendation/Recommendation.vue
```

### 10. 前端页面

前端使用 Vue3、TypeScript、Vite 和 Ant Design Vue。

| 页面 | 文件 | 作用 |
|---|---|---|
| 仪表盘 | `frontend/src/views/dashboard/Dashboard.vue` | 查看系统总体状态。 |
| 文献上传 | `frontend/src/views/documents/DocumentUpload.vue` | 上传文献、预览元数据、拖拽上传。 |
| 文献列表 | `frontend/src/views/documents/DocumentList.vue` | 查看和筛选文献。 |
| 文献详情 | `frontend/src/views/documents/DocumentDetail.vue` | 查看文献元数据、解析结果、知识抽取结果。 |
| 解析任务 | `frontend/src/views/parsing/ParsingTaskList.vue` | 查看解析任务状态。 |
| 知识图谱 | `frontend/src/views/knowledge/KnowledgeGraph.vue` | 查看总知识图谱和论文局部图谱。 |
| 选型推荐 | `frontend/src/views/recommendation/Recommendation.vue` | 输入研究需求，生成推荐路径和完整方案。 |
| 系统信息 | `frontend/src/views/system/SystemInfo.vue` | 查看系统状态和接口信息。 |

前端接口封装：

```text
frontend/src/api/request.ts
frontend/src/api/document.ts
frontend/src/api/knowledge.ts
```

前端类型定义：

```text
frontend/src/types/document.ts
frontend/src/types/knowledge.ts
```

## 三、项目使用的方法

### 1. 文献驱动的方法

本项目的知识来源以用户上传的数字人文文献为主。系统先解析文献，再从文献中抽取实体和关系，最后基于这些实体和关系生成推荐。

这样做的好处是：

```text
推荐结果有文献依据
知识图谱可以追溯来源
后续补充文献后，推荐结果可以继续更新
```

### 2. 轻量知识图谱方法

本项目没有一开始就使用 Neo4j，而是先用 PostgreSQL 保存实体、关系和证据来源。

当前数据结构可以理解为：

```text
knowledge_entities        保存实体
knowledge_relations       保存实体之间的关系
document_entity_mentions  保存实体在文献中的出现
document_chunks           保存原文切片
documents                 保存文献信息
```

这种方法的优点是部署简单、调试方便，适合课程项目和原型系统。如果后续项目规模扩大，可以把这些关系迁移或同步到 Neo4j。

### 3. 词表与本体结合的方法

知识抽取不是随便抽关键词，而是围绕数字人文工具选型场景设计实体类型和关系类型。

例如：

```text
研究对象 -> 方法
方法 -> 技术
方法 -> 工具
技术 -> 工具
方法 -> 成果
```

这些关系定义让系统可以从“用户想做什么”推导到“可以用什么方法和工具”。

### 4. 共现关系抽取方法

系统会在同一个文本切片里观察实体之间是否共同出现。如果两个实体在同一段文本中出现，并且符合预设的本体关系规则，就会生成一条关系。

例如在同一段中出现：

```text
历史人物
知识图谱
Gephi
可视化
```

系统可能生成：

```text
人物 -> 知识图谱
知识图谱 -> Gephi
知识图谱 -> 可视化
```

这种方法不是最复杂的机器学习方法，但它可解释、可控，也便于调试。

### 5. 图谱推荐方法

推荐服务会把用户输入也当作一小段文本，先进行实体识别，再到知识图谱中寻找相关路径。

推荐的基本逻辑是：

```text
识别用户需求实体
  -> 找到相关方法
  -> 找到方法连接的技术
  -> 找到方法或技术连接的工具
  -> 根据文献频次、关系权重、路径完整度、用户约束打分
  -> 输出推荐路径和完整方案
```

其中用户约束包括：

```text
是否开源
是否需要编程
学习曲线高低
是否适合低代码使用
```

### 6. 可视化方法

知识图谱页采用力导向图。它适合展示实体之间的复杂关系。

可视化设计原则是：

```text
颜色区分类型
大小表示频次
线宽表示关系强度
点击节点查看详情
选择论文查看局部图谱
```

这让用户既能看整体知识结构，也能检查某篇论文具体贡献了哪些实体和关系。

## 四、主要代码结构

### 1. 后端代码结构

后端位于 `backend/`。

```text
backend/app/
  api/v1/          接口层
  core/            配置、日志、安全
  db/              数据库连接和模型导入
  models/          SQLAlchemy ORM 模型
  repositories/    数据访问层
  schemas/         Pydantic 输入输出模型
  services/        业务逻辑层
  tasks/           异步任务预留
  utils/           工具函数
```

最重要的后端代码包括：

| 文件 | 作用 |
|---|---|
| `backend/app/main.py` | FastAPI 应用入口，注册路由和中间件。 |
| `backend/app/api/v1/documents.py` | 文献相关接口。 |
| `backend/app/api/v1/knowledge.py` | 知识图谱、推荐、完整方案相关接口。 |
| `backend/app/services/document_service.py` | 文献上传和管理逻辑。 |
| `backend/app/services/parsing_service.py` | 文献解析总流程。 |
| `backend/app/services/metadata_extraction_service.py` | 文献元数据识别。 |
| `backend/app/services/text_extraction_service.py` | PDF、DOCX、文本正文提取。 |
| `backend/app/services/knowledge_extraction_service.py` | 实体和关系抽取。 |
| `backend/app/services/recommendation_service.py` | 工具选型推荐。 |
| `backend/app/services/solution_agent_service.py` | 完整方案生成和图谱推理说明。 |
| `backend/app/services/online_case_service.py` | 线上数字人文案例库。 |

### 2. 前端代码结构

前端位于 `frontend/`。

```text
frontend/src/
  api/          请求接口封装
  components/   公共组件
  layouts/      页面布局
  router/       路由配置
  stores/       Pinia 状态管理
  types/        TypeScript 类型
  utils/        标签和显示工具
  views/        页面
```

最重要的前端代码包括：

| 文件 | 作用 |
|---|---|
| `frontend/src/api/request.ts` | Axios 请求封装和错误处理。 |
| `frontend/src/api/document.ts` | 文献接口调用。 |
| `frontend/src/api/knowledge.ts` | 知识图谱和推荐接口调用。 |
| `frontend/src/views/documents/DocumentUpload.vue` | 文献上传和元数据预览页面。 |
| `frontend/src/views/knowledge/KnowledgeGraph.vue` | 总知识图谱和论文局部图谱可视化。 |
| `frontend/src/views/recommendation/Recommendation.vue` | 工具选型推荐和完整方案生成页面。 |
| `frontend/src/utils/labels.ts` | 实体类型、关系类型的中文标签。 |

### 3. 脚本代码

项目中还有一些辅助脚本：

| 脚本 | 作用 |
|---|---|
| `backend/scripts/batch_ingest_pdfs.py` | 批量导入 PDF 文献。 |
| `backend/scripts/evaluate_metadata.py` | 使用样本 CSV 评估元数据识别效果。 |
| `backend/scripts/rebuild_knowledge_graph.py` | 对已入库文献重新构建知识图谱。 |

## 五、数据库表的作用

| 表 | 作用 |
|---|---|
| `documents` | 保存文献标题、作者、机构、关键词、状态等信息。 |
| `file_objects` | 保存 MinIO 文件对象信息。 |
| `parsing_tasks` | 保存解析任务状态和进度。 |
| `document_chunks` | 保存文献切片文本。 |
| `knowledge_entities` | 保存抽取出的知识实体。 |
| `document_entity_mentions` | 保存某实体在某篇文献中的出现记录。 |
| `knowledge_relations` | 保存实体之间的关系、权重和证据来源。 |

这些表共同支撑了“文献 -> 切片 -> 实体 -> 关系 -> 图谱 -> 推荐”的完整流程。

## 六、接口概览

| 接口 | 作用 |
|---|---|
| `POST /api/v1/documents/upload` | 上传文献。 |
| `POST /api/v1/documents/metadata-preview` | 上传前预览元数据识别结果。 |
| `GET /api/v1/documents` | 获取文献列表。 |
| `GET /api/v1/documents/{id}` | 获取文献详情。 |
| `PUT /api/v1/documents/{id}` | 更新文献元数据。 |
| `GET /api/v1/documents/{id}/preview-url` | 获取 PDF 预览链接。 |
| `POST /api/v1/documents/{id}/parse` | 触发解析。 |
| `GET /api/v1/knowledge/entities` | 获取知识实体。 |
| `GET /api/v1/knowledge/relations` | 获取知识关系。 |
| `GET /api/v1/knowledge/documents/{id}` | 获取单篇文献的局部知识图谱数据。 |
| `POST /api/v1/knowledge/recommendations` | 生成推荐路径摘要。 |
| `POST /api/v1/knowledge/solution-report` | 生成完整选型方案。 |
| `GET /api/v1/knowledge/online-cases` | 获取线上案例库。 |

## 七、如何启动项目

### 1. 启动基础设施

```bash
docker-compose up -d
```

这一步会启动 PostgreSQL 和 MinIO。

### 2. 启动后端

```bash
cd backend
uv sync
alembic upgrade head
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

后端接口地址：

```text
http://127.0.0.1:8000
```

API 文档：

```text
http://127.0.0.1:8000/docs
```

### 3. 启动前端

```bash
cd frontend
pnpm install
pnpm dev
```

前端地址：

```text
http://127.0.0.1:5173
```

## 八、如果要继续修改，从哪里下手

### 1. 想增加新的工具或方法

修改：

```text
backend/app/services/knowledge_lexicon.py
```

在词表里加入新的工具、方法、技术或别名。

### 2. 想调整实体关系规则

修改：

```text
backend/app/services/knowledge_ontology.py
backend/app/services/knowledge_extraction_service.py
```

这里决定哪些实体之间可以形成关系。

### 3. 想优化推荐逻辑

修改：

```text
backend/app/services/recommendation_service.py
```

这里控制推荐得分、约束匹配和方法—技术—工具路径。

### 4. 想优化完整方案文字

修改：

```text
backend/app/services/solution_agent_service.py
```

这里控制完整方案的结构、可读性、图谱推理说明和参考文献格式。

### 5. 想优化知识图谱展示

修改：

```text
frontend/src/views/knowledge/KnowledgeGraph.vue
```

这里控制总图谱、论文局部图谱、节点颜色、布局、交互和说明面板。

### 6. 想优化上传体验

修改：

```text
frontend/src/views/documents/DocumentUpload.vue
frontend/src/components/FileUpload.vue
backend/app/services/metadata_extraction_service.py
```

前端负责拖拽上传和表单交互，后端负责元数据识别。

## 九、当前系统的特点

本系统当前的特点可以概括为：

```text
以文献为基础
以知识图谱组织信息
以实体关系解释推荐
以可读方案输出结果
以局部图谱追溯单篇论文
```

它适合用于数字人文课程、研究设计、工具选型和文献知识整理。相比普通推荐系统，它更强调“为什么推荐”和“推荐依据来自哪里”。

## 十、当前限制与后续方向

当前系统仍然有一些限制：

| 限制 | 说明 |
|---|---|
| 扫描版 PDF 需要 OCR | 如果 PDF 没有文本层，当前不能直接解析正文。 |
| 知识抽取以规则为主 | 结果可解释，但不如大模型抽取灵活。 |
| 来源和年份依赖元数据识别 | 如果 PDF 中没有清楚信息，参考文献可能只显示作者和标题。 |
| 图谱关系来自共现和词表 | 需要人工继续扩充词表和关系规则。 |

后续可以扩展：

```text
接入 OCR
接入大模型做更细粒度实体关系抽取
引入 Neo4j 保存大规模图谱
加入向量检索和 GraphRAG
生成更正式的研究设计书或项目申报书
支持导出推荐方案为 Word / PDF
```

## 十一、总结

这个项目的核心不是简单地上传文献或展示图谱，而是把文献中的数字人文知识组织起来，形成一条可解释的推荐链：

```text
文献证据
  -> 实体与关系
  -> 知识图谱
  -> 图谱推理
  -> 工具选型
  -> 完整方案
```

因此，用户看到的推荐结果应该既能读懂，也能追溯到文献和案例。这也是本系统和普通问答工具、普通文献管理工具最大的区别。

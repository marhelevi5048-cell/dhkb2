# 数字人文知识本体模型

本文档说明本系统当前采用的知识模型。它的目标不是把所有词都放进一个“大词表”，而是把数字人文研究拆成几个层次，让系统能够回答：

```text
这个研究属于什么场景？
要完成什么任务？
处理什么对象和数据来源？
适合什么方法？
方法下面有哪些具体做法？
需要哪些技术和工具？
最后能产出什么？
推荐依据来自哪篇文献或案例？
```

## 一、总体结构

当前模型采用分层结构：

```mermaid
flowchart LR
  Scenario[研究场景] --> Task[研究任务]
  Task --> Problem[研究问题]
  Task --> Object[研究对象]
  Task --> Source[数据来源]
  Problem --> MethodFamily[方法门类]
  MethodFamily --> Method[具体方法]
  Object --> Method
  Theory[理论] --> MethodFamily
  Theory --> Method
  Method --> Step[流程步骤]
  Method --> Technology[技术]
  Method --> Tool[工具]
  Step --> Tool
  Technology --> Tool
  Method --> Outcome[成果]
  Tool --> Constraint[约束条件]
  Document[文献证据] -.支持.-> Method
  Case[案例] -.支持.-> Tool
```

这比原来的“问题 -> 方法 -> 技术 -> 工具”更细，因为它把“我要做什么”和“具体怎么做”分开了。

## 二、实体类型

| 类型 | 含义 | 示例 |
|---|---|---|
| 研究场景 scenario | 数字人文研究所在的大领域 | 古籍整理、历史地图、文化遗产、档案开发 |
| 研究任务 task | 需要完成的具体工作 | 文本转写与校对、实体标注、关系建模、资源发布 |
| 研究问题 problem | 研究中要解决的问题 | 关系发现、主题演化、空间定位、工具选型 |
| 研究对象 data_object | 被研究或被处理的对象 | 人物、地点、文本、地图、档案、图像 |
| 数据来源 data_source | 材料从哪里来 | 学术论文、历史档案、古籍文本、地图资料 |
| 理论 theory | 方法背后的理论或思想 | 空间理论、复杂网络理论、协作学习理论 |
| 方法门类 method_family | 上位方法类别 | 文本分析、网络分析、空间人文分析、知识组织 |
| 具体方法 method | 可以实际执行的方法 | 命名实体识别、主题模型、社会网络分析、知识图谱 |
| 技术 technology | 支撑方法的技术路线 | OCR、NLP、GIS、图数据库、RAG |
| 工具 tool | 可以实际使用的软件或平台 | Gephi、QGIS、Neo4j、Voyant Tools |
| 流程步骤 process_step | 方案执行中的操作环节 | 材料整理、文本清洗、实体抽取、证据回溯 |
| 成果 outcome | 最后形成的结果 | 可视化网络、数据库、数字平台、工具链方案 |
| 约束条件 constraint | 影响选型的限制 | 开源优先、低代码、学习曲线低、长期维护 |
| 案例 case | 外部数字人文项目案例 | Old Bailey Online、CBDB、数字敦煌 |

## 三、概念和具体方法怎么处理

系统把“宽泛概念”和“具体做法”分开。

例如：

```text
文本分析
  -> 文本挖掘
  -> 命名实体识别
  -> 主题模型
  -> 情感分析

网络分析
  -> 社会网络分析
  -> 关系抽取

空间人文分析
  -> 空间分析
  -> 时空分析
  -> 路径识别

知识组织
  -> 知识图谱
  -> 关系抽取
  -> 关联规则分析
```

这样做的好处是：如果用户只说“我想做文本分析”，系统可以先定位到方法门类；如果用户说“我要做命名实体识别”，系统就能落到具体方法，并继续寻找技术和工具。

## 四、核心关系

| 关系 | 含义 |
|---|---|
| includes_task | 一个研究场景包含某类任务 |
| addresses_problem | 一个任务回应某个研究问题 |
| handles_object | 一个任务或场景处理某类对象 |
| uses_data_source | 一个任务使用某类数据来源 |
| solves_problem | 方法回应研究问题 |
| uses_method | 任务使用方法 |
| has_submethod | 方法门类包含具体方法 |
| supports_method | 理论支撑方法 |
| requires_step | 方法需要某些操作步骤 |
| uses_technology | 方法使用技术 |
| uses_tool | 方法或步骤使用工具 |
| implemented_by | 技术可以由工具实现 |
| produces_outcome | 方法产出成果 |
| constrained_by | 方法或工具受到约束条件影响 |
| supported_by_document | 关系或推荐由文献支持 |
| supported_by_case | 关系或推荐由案例支持 |

## 五、推荐时的推理路径

推荐不是直接匹配工具名，而是走一条可解释路径：

```text
用户需求
  -> 识别场景、任务、对象、问题、约束
  -> 在图谱中寻找相关方法门类和具体方法
  -> 连接技术和工具
  -> 检查是否有文献片段或案例支持
  -> 生成可读的方案说明
```

例如用户输入：

```text
我想研究历史人物关系，并把关系可视化，最好不要写太多代码。
```

系统会尽量形成这样的路径：

```text
历史人物关系研究
  -> 关系建模
  -> 人物 / 文本 / 元数据
  -> 网络分析 / 知识组织
  -> 社会网络分析 / 知识图谱
  -> Gephi / Palladio / Neo4j
  -> 可视化网络
  -> 低代码约束
```

## 六、参考的权威建模思路

本模型参考了几个大型数字文化遗产和语义建模体系的思想，但没有直接照搬其中任何一个：

| 来源 | 借鉴点 |
|---|---|
| CIDOC CRM | 强调对象、事件、关系和证据来源，不只存关键词。 |
| Europeana Data Model | 区分真实文化对象、数字对象、聚合资源和元数据。 |
| TaDiRAH | 把数字人文活动拆成研究活动和方法过程。 |
| TEI | 对文本材料、标注和结构化编码有启发。 |
| IIIF | 对图像、地图、手稿等数字资源的呈现和引用有启发。 |
| SKOS | 用上位概念、下位概念、相关概念管理词表。 |
| PROV-O | 强调证据、来源和生成过程，方便追溯。 |

## 七、代码位置

```text
backend/app/services/knowledge_ontology.py
backend/app/services/knowledge_lexicon.py
backend/app/services/knowledge_extraction_service.py
backend/app/services/recommendation_service.py
frontend/src/views/knowledge/KnowledgeGraph.vue
frontend/src/utils/labels.ts
```

当前实现仍然是轻量规则版本。后续如果接入大模型，建议让大模型负责从文献中抽取候选实体和关系，再由这个本体模型做校验和入库。

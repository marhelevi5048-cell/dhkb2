"""数字人文选型推荐知识词表。

词表对齐分层本体：研究场景、研究任务、研究问题、研究对象、数据来源、
理论、方法门类、具体方法、技术、工具、流程步骤、成果和约束。
抽取层仍采用确定性规则，方便教学演示和结果追溯；后续可以在此基础上接入 LLM 扩展候选词。
"""

from __future__ import annotations

from app.services.knowledge_ontology import ENTITY_TYPE_ORDER


LEXICON: dict[str, list[dict]] = {
    "problem": [
        {
            "name": "文本识别与转写",
            "aliases": ["文本识别", "文字识别", "OCR", "转写", "众包转写", "手稿识别"],
            "description": "将扫描图像、手稿或古籍影像转换为可计算文本。",
        },
        {
            "name": "实体识别与知识组织",
            "aliases": ["实体识别", "知识组织", "知识发现", "知识抽取", "信息抽取"],
            "description": "从文献或资料中识别人物、地点、时间、概念等知识单元并组织起来。",
        },
        {
            "name": "关系发现",
            "aliases": ["关系发现", "关系抽取", "人物关系", "关联发现", "关系网络"],
            "description": "发现人物、机构、地点、事件、概念之间的显性或隐性关系。",
        },
        {
            "name": "空间定位与时空分析",
            "aliases": ["空间定位", "时空分析", "地理信息化", "历史地理", "迁徙", "路线复原"],
            "description": "将人文资料转换为空间或时空数据并进行分析。",
        },
        {
            "name": "主题演化与热点分析",
            "aliases": ["主题演化", "热点分析", "研究热点", "主题发现", "范式转向"],
            "description": "识别文献、项目或文本集合中的主题结构与变化趋势。",
        },
        {
            "name": "可视化表达",
            "aliases": ["可视化表达", "可视化呈现", "数据可视化", "知识可视化", "图谱展示"],
            "description": "将分析结果转换为网络、地图、时间线、仪表盘等可读界面。",
        },
        {
            "name": "资源关联聚合",
            "aliases": [
                "资源聚合",
                "关联聚合",
                "多源整合",
                "数据整合",
                "资源整合",
                "interoperability",
                "semantic interoperability",
                "data interoperability",
            ],
            "description": "整合多源异构文献、档案、图像或项目数据。",
        },
        {
            "name": "工具选型与技术路线设计",
            "aliases": [
                "工具选型",
                "技术路线",
                "方案推荐",
                "工具推荐",
                "技术选型",
                "tool discovery",
                "tool recommendation",
                "recommendation system",
                "recommender system",
            ],
            "description": "根据任务、对象和约束推荐方法、技术与工具组合。",
        },
        {
            "name": "工具评估",
            "aliases": ["工具评估", "工具比较", "工具评价", "适用性评价", "技术评估"],
            "description": "比较不同数字人文工具的适用范围、成本、学习曲线和产出效果。",
        },
    ],
    "scenario": [
        {"name": "古籍整理", "aliases": ["古籍整理", "古籍数字化", "农业古籍", "古籍文本"]},
        {"name": "历史地图", "aliases": ["历史地图", "历史GIS", "古旧地图", "TGIS"]},
        {"name": "文化遗产", "aliases": ["文化遗产", "遗产数字化", "非遗", "非物质文化遗产"]},
        {"name": "档案开发", "aliases": ["档案开发", "档案数字化", "历史档案", "档案文献", "archive", "archives"]},
        {"name": "文学研究", "aliases": ["文学研究", "古代文学", "诗词", "文学文本"]},
        {"name": "数字人文教学", "aliases": ["数字人文教学", "课程教学", "实验教学", "iSchool", "digital humanities"]},
        {"name": "项目展示", "aliases": ["项目展示", "展览展示", "公共服务", "纪念馆"]},
        {"name": "文献分析", "aliases": ["文献分析", "论文分析", "文献计量", "项目透视"]},
        {"name": "图书馆服务", "aliases": ["图书馆服务", "高校图书馆", "数字人文服务", "digital library", "digital libraries", "GLAM"]},
    ],
    "task": [
        {
            "name": "文本转写与校对",
            "aliases": ["文本转写", "转写任务", "众包转写", "人工转写", "校对", "人工校验"],
            "description": "把图像、扫描件、手稿或古籍资料转成可靠文本，并进行人工校验。",
        },
        {
            "name": "实体标注",
            "aliases": ["实体标注", "人物标注", "地名标注", "机构标注", "语义标注"],
            "description": "对文本、图像或表格中的人物、地点、机构、时间等对象进行标注。",
        },
        {
            "name": "关系建模",
            "aliases": ["关系建模", "关系整理", "关系确认", "关系网络构建", "关系图谱构建"],
            "description": "把对象之间的合作、共现、从属、传播等关系整理成可计算结构。",
        },
        {
            "name": "空间配准与制图",
            "aliases": ["空间配准", "地理配准", "地图配准", "地名匹配", "制图"],
            "description": "把地点、地图和坐标系统对应起来，形成可分析的空间数据。",
        },
        {
            "name": "主题识别",
            "aliases": ["主题识别", "主题发现", "主题演化", "热点识别"],
            "description": "识别文本或文献集合中的主题、热点和变化趋势。",
        },
        {
            "name": "工具选型",
            "aliases": ["工具选型", "工具推荐", "技术路线设计", "方案设计"],
            "description": "根据研究目标、材料类型和限制条件选择方法、技术和工具。",
        },
        {
            "name": "资源发布",
            "aliases": ["资源发布", "平台发布", "公众展示", "资源开放", "成果展示"],
            "description": "把数据、图谱、地图或展陈内容发布为可访问的数字平台或展示页面。",
        },
    ],
    "theory": [
        {"name": "媒介理论", "aliases": ["媒介理论", "媒介转译"]},
        {"name": "叙事理论", "aliases": ["叙事理论", "空间叙事"]},
        {"name": "空间理论", "aliases": ["空间理论", "空间人文"]},
        {"name": "复杂网络理论", "aliases": ["复杂网络理论", "网络理论"]},
        {"name": "信息可视化理论", "aliases": ["信息可视化理论", "可视化理论"]},
        {"name": "协作学习理论", "aliases": ["协作学习", "众包协作", "协作学习理论"]},
        {"name": "本体理论", "aliases": ["本体理论", "ontology", "ontologies", "ontological", "CIDOC CRM"]},
        {"name": "关联开放数据理论", "aliases": ["关联开放数据", "Linked Open Data", "LOD", "semantic web"]},
        {"name": "学术原语", "aliases": ["学术原语", "scholarly primitives"]},
    ],
    "method_family": [
        {
            "name": "文本分析",
            "aliases": ["文本分析", "文本挖掘", "语料分析", "自然语言处理分析"],
            "description": "围绕文本清洗、分词、实体识别、主题识别和语义分析的一组方法。",
        },
        {
            "name": "网络分析",
            "aliases": ["网络分析", "关系网络分析", "社会关系分析"],
            "description": "把人物、机构、地点或概念看作节点，把关系看作边，分析结构和位置。",
        },
        {
            "name": "空间人文分析",
            "aliases": ["空间人文分析", "空间人文", "历史GIS分析", "空间分析", "时空分析"],
            "description": "把人文材料放入空间或时空坐标中，观察分布、迁徙、路线和区域差异。",
        },
        {
            "name": "知识组织",
            "aliases": [
                "知识组织",
                "知识表示",
                "本体构建",
                "知识图谱构建",
                "taxonomy",
                "classification",
                "controlled vocabulary",
                "knowledge organization",
                "ontology engineering",
            ],
            "description": "用实体、概念、关系和证据组织人文知识，使其可以查询、解释和复用。",
        },
        {
            "name": "可视化叙事",
            "aliases": ["可视化叙事", "可视化表达", "交互式展示", "知识可视化"],
            "description": "用图、地图、时间线、仪表盘或交互界面表达研究过程和结果。",
        },
        {
            "name": "文献计量分析",
            "aliases": ["文献计量分析", "科学计量分析", "研究热点分析"],
            "description": "基于题录、关键词、引文或作者机构数据分析研究主题和学术结构。",
        },
    ],
    "method": [
        {"name": "文本挖掘", "aliases": ["文本挖掘", "text mining"]},
        {"name": "主题模型", "aliases": ["主题模型", "topic modeling", "LDA", "BERTopic"]},
        {"name": "社会网络分析", "aliases": ["社会网络分析", "social network analysis", "SNA", "网络分析"]},
        {"name": "空间分析", "aliases": ["空间分析", "spatial analysis", "GIS分析"]},
        {"name": "时空分析", "aliases": ["时空分析", "时空数据分析", "时间地理"]},
        {"name": "词频分析", "aliases": ["词频分析", "词频统计", "关键词统计"]},
        {"name": "情感分析", "aliases": ["情感分析", "sentiment analysis"]},
        {"name": "命名实体识别", "aliases": ["命名实体识别", "NER", "实体识别"]},
        {"name": "关系抽取", "aliases": ["关系抽取", "关系发现", "关系识别"]},
        {"name": "文献计量", "aliases": ["文献计量", "bibliometrics", "科学计量"]},
        {"name": "知识图谱", "aliases": ["知识图谱", "knowledge graph", "语义网络"]},
        {"name": "本体建模", "aliases": ["本体建模", "ontology modeling", "ontology design", "conceptual model", "conceptual modeling"]},
        {"name": "关联开放数据", "aliases": ["关联开放数据", "linked open data", "LOD", "linked data"]},
        {"name": "数据可视化", "aliases": ["数据可视化", "可视化分析", "visualization"]},
        {"name": "交互式可视化", "aliases": ["交互式可视化", "交互可视化", "互动可视化", "交互展示"]},
        {"name": "机器学习", "aliases": ["机器学习", "machine learning"]},
        {"name": "关联规则分析", "aliases": ["关联规则", "关联规则分析", "association rule"]},
        {"name": "路径识别", "aliases": ["路径识别", "路径检索", "路径推理"]},
    ],
    "technology": [
        {"name": "OCR", "aliases": ["OCR", "光学字符识别", "版面识别"]},
        {"name": "NLP", "aliases": ["NLP", "自然语言处理"]},
        {"name": "GIS", "aliases": ["GIS", "地理信息系统", "地理编码"]},
        {"name": "图数据库", "aliases": ["图数据库", "graph database"]},
        {"name": "向量检索", "aliases": ["向量检索", "vector search", "语义检索"]},
        {"name": "RAG", "aliases": ["RAG", "检索增强生成", "retrieval-augmented generation", "retrieval augmented generation"]},
        {"name": "GraphRAG", "aliases": ["GraphRAG", "图增强检索", "graph retrieval-augmented generation", "query-focused summarization"]},
        {"name": "大语言模型", "aliases": ["大语言模型", "LLM", "large language model"]},
        {"name": "关系型数据库", "aliases": ["关系型数据库", "PostgreSQL", "MySQL"]},
        {"name": "三维建模", "aliases": ["三维建模", "3D建模", "3D虚拟技术", "XR"]},
        {"name": "知识表示", "aliases": ["知识表示", "本体", "ontology", "RDF", "SPARQL", "semantic model", "metadata schema"]},
    ],
    "tool": [
        {"name": "Gephi", "aliases": ["Gephi"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "medium"}},
        {"name": "QGIS", "aliases": ["QGIS"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "medium"}},
        {"name": "ArcGIS", "aliases": ["ArcGIS"], "metadata": {"open_source": False, "programming_required": False, "learning_curve": "medium"}},
        {"name": "Voyant Tools", "aliases": ["Voyant Tools", "Voyant"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "low"}},
        {"name": "AntConc", "aliases": ["AntConc"], "metadata": {"open_source": False, "programming_required": False, "learning_curve": "low"}},
        {"name": "Palladio", "aliases": ["Palladio"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "low"}},
        {"name": "Neo4j", "aliases": ["Neo4j"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
        {"name": "Cytoscape", "aliases": ["Cytoscape"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "medium"}},
        {"name": "OpenRefine", "aliases": ["OpenRefine"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "low"}},
        {"name": "PaddleOCR", "aliases": ["PaddleOCR"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
        {"name": "Tesseract", "aliases": ["Tesseract"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
        {"name": "Python", "aliases": ["Python"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
        {"name": "R", "aliases": ["R语言", "R language"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
        {"name": "Tableau", "aliases": ["Tableau"], "metadata": {"open_source": False, "programming_required": False, "learning_curve": "low"}},
        {"name": "D3.js", "aliases": ["D3.js", "D3"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "high"}},
        {"name": "ECharts", "aliases": ["ECharts"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
        {"name": "Omeka", "aliases": ["Omeka"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "medium"}},
        {"name": "Recogito", "aliases": ["Recogito"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "low"}},
        {"name": "CiteSpace", "aliases": ["CiteSpace", "Citespace"], "metadata": {"open_source": False, "programming_required": False, "learning_curve": "medium"}},
        {"name": "VOSviewer", "aliases": ["VOSviewer"], "metadata": {"open_source": False, "programming_required": False, "learning_curve": "low"}},
        {"name": "Stellarium", "aliases": ["Stellarium"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "low"}},
        {"name": "Wikidata", "aliases": ["Wikidata"], "metadata": {"open_source": True, "programming_required": False, "learning_curve": "medium"}},
        {"name": "SPARQL", "aliases": ["SPARQL"], "metadata": {"open_source": True, "programming_required": True, "learning_curve": "medium"}},
    ],
    "data_object": [
        {"name": "文本", "aliases": ["文本", "语料", "corpus"]},
        {"name": "图像", "aliases": ["图像", "图片", "image", "影像"]},
        {"name": "地图", "aliases": ["地图", "map", "地理数据"]},
        {"name": "档案", "aliases": ["档案", "archive", "文献档案"]},
        {"name": "表格", "aliases": ["表格", "table", "结构化数据"]},
        {"name": "音频", "aliases": ["音频", "audio", "声音档案"]},
        {"name": "视频", "aliases": ["视频", "video"]},
        {"name": "元数据", "aliases": ["元数据", "metadata", "题录"]},
        {"name": "本体概念", "aliases": ["本体概念", "class", "classes", "concept", "concepts", "property", "properties"]},
        {"name": "人物", "aliases": ["人物", "历史人物", "名人", "人物关系", "人名"]},
        {"name": "机构", "aliases": ["机构", "组织", "学术机构", "研究机构"]},
        {"name": "事件", "aliases": ["事件", "历史事件", "活动"]},
        {"name": "作品", "aliases": ["作品", "文学作品", "著作", "文本作品"]},
        {"name": "地点", "aliases": ["地点", "地名", "地理实体"]},
        {"name": "时间", "aliases": ["时间", "年代", "时序"]},
    ],
    "data_source": [
        {"name": "学术论文", "aliases": ["学术论文", "论文", "研究文献", "文献资料"]},
        {"name": "历史档案", "aliases": ["历史档案", "档案资料", "馆藏档案"]},
        {"name": "古籍文本", "aliases": ["古籍文本", "古籍文献", "古籍资料"]},
        {"name": "地图资料", "aliases": ["地图资料", "古旧地图", "历史地图资料"]},
        {"name": "图像资料", "aliases": ["图像资料", "影像资料", "数字图像"]},
        {"name": "口述史资料", "aliases": ["口述史", "访谈资料", "口述史资料"]},
        {"name": "元数据表", "aliases": ["元数据表", "题录数据", "元数据记录"]},
        {"name": "项目案例", "aliases": ["项目案例", "案例资料", "数字人文项目"]},
        {"name": "开放数据集", "aliases": ["开放数据集", "open dataset", "open data", "research data"]},
        {"name": "学术传播数据", "aliases": ["学术传播数据", "scholarly communication", "scholarly metadata"]},
    ],
    "process_step": [
        {"name": "材料整理", "aliases": ["材料整理", "资料整理", "数据整理"]},
        {"name": "文本清洗", "aliases": ["文本清洗", "数据清洗", "清洗数据"]},
        {"name": "OCR识别", "aliases": ["OCR识别", "文字识别", "光学字符识别"]},
        {"name": "实体抽取", "aliases": ["实体抽取", "实体识别", "命名实体识别"]},
        {"name": "人工校验", "aliases": ["人工校验", "人工核对", "校验"]},
        {"name": "关系建模", "aliases": ["关系建模", "关系抽取", "关系确认"]},
        {"name": "可视化呈现", "aliases": ["可视化呈现", "可视化展示", "图谱展示"]},
        {"name": "证据回溯", "aliases": ["证据回溯", "证据追溯", "来源追溯"]},
    ],
    "constraint": [
        {"name": "开源优先", "aliases": ["开源优先", "开源", "open source"]},
        {"name": "低代码", "aliases": ["低代码", "不写代码", "不编程", "少代码", "不会编程"]},
        {"name": "学习曲线低", "aliases": ["学习曲线低", "易上手", "简单", "入门"]},
        {"name": "小规模数据", "aliases": ["小规模数据", "样本较少", "小型研究"]},
        {"name": "长期维护", "aliases": ["长期维护", "可持续", "持续更新"]},
        {"name": "公众展示", "aliases": ["公众展示", "公开展示", "展览展示"]},
        {"name": "教学演示", "aliases": ["教学演示", "课堂演示", "课程作业"]},
    ],
    "outcome": [
        {"name": "关系矩阵", "aliases": ["关系矩阵", "共现矩阵", "邻接矩阵"]},
        {"name": "可视化网络", "aliases": ["可视化网络", "网络图", "知识网络"]},
        {"name": "工具链方案", "aliases": ["工具链", "技术栈", "选型方案"]},
        {"name": "数据库", "aliases": ["数据库", "资源库", "资料库"]},
        {"name": "数字平台", "aliases": ["数字平台", "平台", "系统"]},
    ],
}


def iter_terms() -> list[tuple[str, dict]]:
    rows: list[tuple[str, dict]] = []
    for entity_type in ENTITY_TYPE_ORDER:
        for entry in LEXICON.get(entity_type, []):
            rows.append((entity_type, entry))
    return rows

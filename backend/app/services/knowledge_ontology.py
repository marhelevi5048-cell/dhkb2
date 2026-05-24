"""Ontology definitions for the DH technology/tool recommendation graph.

The model keeps the existing database shape: entity and relation types are still
stored as strings.  The richer ontology below gives those strings clearer layers,
so old parsed data keeps working while new parsing can build a more useful graph.
"""

ENTITY_TYPE_LABELS: dict[str, str] = {
    "problem": "研究问题",
    "scenario": "研究场景",
    "task": "研究任务",
    "data_object": "研究对象",
    "data_source": "数据来源",
    "theory": "理论",
    "method_family": "方法门类",
    "method": "具体方法",
    "technology": "技术",
    "tool": "工具",
    "process_step": "流程步骤",
    "outcome": "成果",
    "constraint": "约束条件",
    "case": "案例",
    "place": "具体地点",
    "person": "具体人物",
    "organization": "具体机构",
    "work": "具体作品",
    "project": "具体项目",
    "event": "具体事件",
}

ENTITY_TYPE_ORDER: list[str] = [
    "scenario",
    "task",
    "problem",
    "data_object",
    "data_source",
    "theory",
    "method_family",
    "method",
    "technology",
    "tool",
    "process_step",
    "outcome",
    "constraint",
    "case",
    "place",
    "person",
    "organization",
    "work",
    "project",
    "event",
]

ENTITY_TYPE_LAYERS: dict[str, str] = {
    "problem": "question_layer",
    "scenario": "context_layer",
    "task": "task_layer",
    "data_object": "data_layer",
    "data_source": "data_layer",
    "theory": "concept_layer",
    "method_family": "method_layer",
    "method": "method_layer",
    "technology": "implementation_layer",
    "tool": "implementation_layer",
    "process_step": "workflow_layer",
    "outcome": "output_layer",
    "constraint": "constraint_layer",
    "case": "evidence_layer",
    "place": "instance_layer",
    "person": "instance_layer",
    "organization": "instance_layer",
    "work": "instance_layer",
    "project": "instance_layer",
    "event": "instance_layer",
}

RELATION_TYPE_LABELS: dict[str, str] = {
    "includes_task": "包含任务",
    "addresses_problem": "回应问题",
    "occurs_in_scenario": "发生于场景",
    "belongs_to_scenario": "属于场景",
    "handles_object": "处理对象",
    "uses_data_source": "使用数据来源",
    "provides_object": "提供对象",
    "solves_problem": "解决问题",
    "uses_method": "使用方法",
    "applies_method": "适用方法",
    "has_submethod": "包含具体方法",
    "supports_method": "支撑方法",
    "requires_step": "需要步骤",
    "followed_by": "后续步骤",
    "uses_technology": "使用技术",
    "uses_tool": "使用工具",
    "implemented_by": "由工具实现",
    "analyzed_by": "可被分析",
    "produces_outcome": "产出成果",
    "supports_outcome": "支撑成果",
    "suitable_for": "适合",
    "constrained_by": "受约束",
    "compatible_with": "配套使用",
    "supported_by_document": "由文献支持",
    "supported_by_case": "由案例支持",
    "has_evidence_snippet": "有证据片段",
    "broader_than": "上位概念",
    "narrower_than": "下位概念",
    "related_to": "相关",
    "related_problem": "相关问题",
    "related_scenario": "相关场景",
    "related_task": "相关任务",
    "related_method_family": "相关方法门类",
    "related_method": "相关方法",
    "related_technology": "相关技术",
    "related_tool": "相关工具",
    "related_object": "相关对象",
    "related_place": "相关地点",
    "related_person": "相关人物",
    "related_organization": "相关机构",
    "related_work": "相关作品",
    "related_project": "相关项目",
    "related_event": "相关事件",
    "instance_of": "实例属于",
}

# Co-occurrence rules used by the lightweight extractor.  They deliberately form
# a layered path: scenario -> task -> object/source -> method -> tech/tool -> outcome.
RELATION_RULES: list[dict] = [
    {"source": "scenario", "target": "task", "type": "includes_task", "weight": 16},
    {"source": "task", "target": "problem", "type": "addresses_problem", "weight": 12},
    {"source": "problem", "target": "scenario", "type": "occurs_in_scenario", "weight": 8},
    {"source": "task", "target": "scenario", "type": "belongs_to_scenario", "weight": 8},
    {"source": "scenario", "target": "data_object", "type": "handles_object", "weight": 8},
    {"source": "task", "target": "data_object", "type": "handles_object", "weight": 14},
    {"source": "task", "target": "data_source", "type": "uses_data_source", "weight": 10},
    {"source": "data_source", "target": "data_object", "type": "provides_object", "weight": 8},
    {"source": "problem", "target": "method_family", "type": "solves_problem", "weight": 18},
    {"source": "problem", "target": "method", "type": "solves_problem", "weight": 22},
    {"source": "scenario", "target": "method_family", "type": "applies_method", "weight": 12},
    {"source": "scenario", "target": "method", "type": "applies_method", "weight": 18},
    {"source": "task", "target": "method_family", "type": "uses_method", "weight": 18},
    {"source": "task", "target": "method", "type": "uses_method", "weight": 22},
    {"source": "data_object", "target": "method_family", "type": "analyzed_by", "weight": 10},
    {"source": "data_object", "target": "method", "type": "analyzed_by", "weight": 16},
    {"source": "theory", "target": "method_family", "type": "supports_method", "weight": 10},
    {"source": "theory", "target": "method", "type": "supports_method", "weight": 12},
    {"source": "method_family", "target": "method", "type": "has_submethod", "weight": 22},
    {"source": "method_family", "target": "technology", "type": "uses_technology", "weight": 10},
    {"source": "method", "target": "technology", "type": "uses_technology", "weight": 18},
    {"source": "method_family", "target": "tool", "type": "uses_tool", "weight": 8},
    {"source": "method", "target": "tool", "type": "uses_tool", "weight": 14},
    {"source": "method_family", "target": "process_step", "type": "requires_step", "weight": 8},
    {"source": "method", "target": "process_step", "type": "requires_step", "weight": 12},
    {"source": "process_step", "target": "tool", "type": "uses_tool", "weight": 10},
    {"source": "technology", "target": "tool", "type": "implemented_by", "weight": 16},
    {"source": "method_family", "target": "outcome", "type": "produces_outcome", "weight": 8},
    {"source": "method", "target": "outcome", "type": "produces_outcome", "weight": 10},
    {"source": "technology", "target": "outcome", "type": "supports_outcome", "weight": 8},
    {"source": "method", "target": "constraint", "type": "constrained_by", "weight": 6},
    {"source": "tool", "target": "constraint", "type": "constrained_by", "weight": 6},
]

SAME_TYPE_RELATIONS: dict[str, str] = {
    "problem": "related_problem",
    "scenario": "related_scenario",
    "task": "related_task",
    "data_object": "related_object",
    "method_family": "related_method_family",
    "method": "related_method",
    "technology": "related_technology",
    "tool": "related_tool",
    "place": "related_place",
    "person": "related_person",
    "organization": "related_organization",
    "work": "related_work",
    "project": "related_project",
    "event": "related_event",
}

RECOMMENDATION_INPUT_TYPES = {
    "problem",
    "scenario",
    "task",
    "data_object",
    "data_source",
    "theory",
    "method_family",
    "method",
    "technology",
    "tool",
    "process_step",
    "outcome",
    "constraint",
}

METHOD_RECOMMENDATION_TYPES = {"method", "method_family"}
TECHNOLOGY_TYPES = {"technology"}
TOOL_TYPES = {"tool"}

METHOD_FAMILY_BY_METHOD: dict[str, str] = {
    "文本挖掘": "文本分析",
    "主题模型": "文本分析",
    "词频分析": "文本分析",
    "情感分析": "文本分析",
    "命名实体识别": "文本分析",
    "机器学习": "文本分析",
    "社会网络分析": "网络分析",
    "关系抽取": "知识组织",
    "知识图谱": "知识组织",
    "本体建模": "知识组织",
    "关联开放数据": "知识组织",
    "关联规则分析": "知识组织",
    "空间分析": "空间人文分析",
    "时空分析": "空间人文分析",
    "路径识别": "空间人文分析",
    "文献计量": "文献计量分析",
    "数据可视化": "可视化叙事",
    "交互式可视化": "可视化叙事",
}

METHOD_INBOUND_RELATIONS = {
    "solves_problem",
    "applies_method",
    "analyzed_by",
    "supports_method",
    "uses_method",
    "has_submethod",
}
METHOD_TECH_RELATION = "uses_technology"
METHOD_TECH_RELATIONS = {METHOD_TECH_RELATION}
METHOD_TOOL_RELATION = "uses_tool"
METHOD_TOOL_RELATIONS = {METHOD_TOOL_RELATION}
TECH_TOOL_RELATION = "implemented_by"
TECH_TOOL_RELATIONS = {TECH_TOOL_RELATION, "compatible_with"}

TOOL_ROLE_BY_NAME: dict[str, set[str]] = {
    "OpenRefine": {"data_cleaning", "metadata_cleaning", "low_code"},
    "Gephi": {"network_visualization", "network_analysis", "low_code"},
    "Palladio": {"network_visualization", "map_visualization", "low_code", "teaching"},
    "Cytoscape": {"network_visualization", "network_analysis", "low_code"},
    "VOSviewer": {"bibliometric_network", "cooccurrence_network", "low_code"},
    "Neo4j": {"graph_database", "graph_query", "advanced"},
    "QGIS": {"gis_mapping", "spatial_analysis", "low_code"},
    "ArcGIS": {"gis_mapping", "spatial_analysis", "low_code"},
    "Voyant Tools": {"text_analysis", "text_visualization", "low_code"},
    "AntConc": {"corpus_analysis", "text_analysis", "low_code"},
    "PaddleOCR": {"ocr", "text_extraction", "advanced"},
    "Tesseract": {"ocr", "text_extraction", "advanced"},
    "Recogito": {"annotation", "entity_annotation", "low_code"},
    "Python": {"automation", "nlp", "data_processing", "advanced"},
    "R": {"statistics", "bibliometrics", "advanced"},
    "Tableau": {"dashboard", "visualization", "low_code"},
    "ECharts": {"interactive_visualization", "web_publishing", "advanced"},
    "D3.js": {"custom_visualization", "web_publishing", "advanced"},
    "Omeka": {"digital_exhibition", "publishing", "low_code"},
    "CiteSpace": {"bibliometrics", "knowledge_mapping", "low_code"},
    "Wikidata": {"linked_open_data", "external_knowledge_base"},
    "SPARQL": {"linked_open_data_query", "advanced"},
}

TOOL_CHAIN_TEMPLATES: list[dict] = [
    {
        "name": "关系网络建模链",
        "cues": {"关系", "人物", "网络", "知识图谱", "社会网络分析", "关系抽取"},
        "stages": [
            ("数据整理", ["表格/CSV", "OpenRefine"]),
            ("关系建模", ["实体表", "关系表"]),
            ("网络可视化", ["Gephi", "Palladio", "Cytoscape", "VOSviewer"]),
        ],
        "level": "beginner",
    },
    {
        "name": "图数据库维护链",
        "cues": {"图数据库", "长期维护", "复杂查询", "Neo4j", "数据维护", "知识库平台"},
        "stages": [
            ("数据清洗", ["OpenRefine", "Python"]),
            ("图数据存储", ["Neo4j"]),
            ("查询与展示", ["Gephi", "ECharts", "D3.js"]),
        ],
        "level": "advanced",
    },
    {
        "name": "文本获取与分析链",
        "cues": {"文本", "古籍", "OCR", "文本挖掘", "词频分析", "主题模型"},
        "stages": [
            ("文本获取", ["PaddleOCR", "Tesseract", "人工校对"]),
            ("文本清洗", ["OpenRefine", "表格/CSV"]),
            ("文本分析", ["Voyant Tools", "AntConc"]),
        ],
        "level": "beginner",
    },
    {
        "name": "空间分析制图链",
        "cues": {"地点", "地名", "地图", "GIS", "空间分析", "时空分析"},
        "stages": [
            ("地点整理", ["表格/CSV", "OpenRefine"]),
            ("空间制图", ["QGIS", "ArcGIS"]),
            ("成果展示", ["QGIS", "Palladio", "ECharts"]),
        ],
        "level": "beginner",
    },
    {
        "name": "文献计量分析链",
        "cues": {"文献", "题录", "关键词", "文献计量", "研究热点"},
        "stages": [
            ("题录清洗", ["OpenRefine", "表格/CSV"]),
            ("共现分析", ["VOSviewer", "CiteSpace"]),
            ("结果解释", ["Gephi", "Tableau"]),
        ],
        "level": "beginner",
    },
    {
        "name": "数字展示发布链",
        "cues": {"展示", "平台", "资源发布", "公众展示", "数字平台"},
        "stages": [
            ("资源整理", ["OpenRefine", "表格/CSV"]),
            ("内容管理", ["Omeka"]),
            ("交互展示", ["ECharts", "D3.js", "Tableau"]),
        ],
        "level": "publishing",
    },
]


def entity_type_label(entity_type: str) -> str:
    return ENTITY_TYPE_LABELS.get(entity_type, entity_type)

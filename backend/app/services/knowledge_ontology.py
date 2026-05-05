"""Ontology definitions for the DH technology/tool recommendation graph."""

ENTITY_TYPE_LABELS: dict[str, str] = {
    "problem": "问题",
    "scenario": "场景",
    "theory": "理论",
    "method": "方法",
    "technology": "技术",
    "tool": "工具",
    "data_object": "对象",
    "outcome": "成果",
}

ENTITY_TYPE_ORDER: list[str] = [
    "problem",
    "scenario",
    "data_object",
    "theory",
    "method",
    "technology",
    "tool",
    "outcome",
]

RELATION_TYPE_LABELS: dict[str, str] = {
    "occurs_in_scenario": "发生于场景",
    "handles_object": "处理对象",
    "solves_problem": "解决问题",
    "applies_method": "适用方法",
    "supports_method": "支撑方法",
    "uses_technology": "使用技术",
    "uses_tool": "使用工具",
    "implemented_by": "由工具实现",
    "analyzed_by": "可被分析",
    "produces_outcome": "产出成果",
    "supports_outcome": "支撑成果",
    "compatible_with": "配套使用",
    "related_problem": "相关问题",
    "related_method": "相关方法",
    "related_technology": "相关技术",
    "related_tool": "相关工具",
}

RELATION_RULES: list[dict] = [
    {"source": "problem", "target": "scenario", "type": "occurs_in_scenario", "weight": 8},
    {"source": "scenario", "target": "data_object", "type": "handles_object", "weight": 8},
    {"source": "problem", "target": "method", "type": "solves_problem", "weight": 22},
    {"source": "scenario", "target": "method", "type": "applies_method", "weight": 18},
    {"source": "data_object", "target": "method", "type": "analyzed_by", "weight": 16},
    {"source": "theory", "target": "method", "type": "supports_method", "weight": 12},
    {"source": "method", "target": "technology", "type": "uses_technology", "weight": 18},
    {"source": "method", "target": "tool", "type": "uses_tool", "weight": 14},
    {"source": "technology", "target": "tool", "type": "implemented_by", "weight": 16},
    {"source": "method", "target": "outcome", "type": "produces_outcome", "weight": 10},
    {"source": "technology", "target": "outcome", "type": "supports_outcome", "weight": 8},
]

SAME_TYPE_RELATIONS: dict[str, str] = {
    "problem": "related_problem",
    "method": "related_method",
    "technology": "related_technology",
    "tool": "related_tool",
}

RECOMMENDATION_INPUT_TYPES = {"problem", "scenario", "data_object", "theory", "method", "technology", "tool"}

METHOD_INBOUND_RELATIONS = {"solves_problem", "applies_method", "analyzed_by", "supports_method"}
METHOD_TECH_RELATION = "uses_technology"
METHOD_TOOL_RELATION = "uses_tool"
TECH_TOOL_RELATION = "implemented_by"

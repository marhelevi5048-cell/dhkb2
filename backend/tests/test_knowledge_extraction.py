from app.services.knowledge_extraction_service import knowledge_extraction_service


def test_extracts_recommendation_path_entities_and_relations():
    text = (
        "历史人物关系研究需要对档案和文本进行命名实体识别、关系抽取和知识图谱构建，"
        "并使用NLP、图数据库、Neo4j和Gephi进行可视化表达。"
    )

    mentions, relations = knowledge_extraction_service.extract_from_chunks(
        [{"chunk_index": 0, "content": text}]
    )

    mention_keys = {(item["entity_type"], item["name"]) for item in mentions}
    relation_keys = {
        (
            item["source_type"],
            item["source_name"],
            item["relation_type"],
            item["target_type"],
            item["target_name"],
        )
        for item in relations
    }

    assert ("problem", "关系发现") in mention_keys
    assert ("data_object", "档案") in mention_keys
    assert ("method", "命名实体识别") in mention_keys
    assert ("technology", "NLP") in mention_keys
    assert ("tool", "Neo4j") in mention_keys

    assert (
        "problem",
        "关系发现",
        "solves_problem",
        "method",
        "命名实体识别",
    ) in relation_keys
    assert (
        "method",
        "知识图谱",
        "uses_technology",
        "technology",
        "图数据库",
    ) in relation_keys
    assert (
        "technology",
        "图数据库",
        "implemented_by",
        "tool",
        "Neo4j",
    ) in relation_keys

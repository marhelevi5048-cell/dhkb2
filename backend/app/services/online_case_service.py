from __future__ import annotations

from app.schemas.knowledge import KnowledgeEntityRead, OnlineCaseRead, RecommendationPlan


ONLINE_CASES: list[dict] = [
    {
        "id": "old-bailey-online",
        "title": "Old Bailey Online",
        "url": "https://www.oldbaileyonline.org/",
        "organization": "University of Sheffield / University of Hertfordshire 等",
        "description": "伦敦中央刑事法庭审判记录数字库，适合作为历史文本检索、司法史数据分析和社会史研究案例。",
        "scenarios": ["档案开发", "文献分析", "文学研究"],
        "methods": ["文本挖掘", "命名实体识别", "数据可视化"],
        "technologies": ["NLP", "关系型数据库"],
        "tools": ["Python"],
        "data_objects": ["文本", "档案", "元数据", "人物"],
        "takeaways": ["把大规模历史文本转成可检索数据库", "可支持关键词、人物、罪名、时间等多维检索"],
    },
    {
        "id": "mapping-republic-of-letters",
        "title": "Mapping the Republic of Letters",
        "url": "https://republicofletters.stanford.edu/",
        "organization": "Stanford University",
        "description": "基于书信、人物和地点数据重建启蒙时期知识交流网络的经典数字人文项目。",
        "scenarios": ["文献分析", "历史地图", "文学研究"],
        "methods": ["社会网络分析", "空间分析", "数据可视化"],
        "technologies": ["GIS", "知识表示"],
        "tools": ["Palladio", "Gephi"],
        "data_objects": ["人物", "地点", "时间", "元数据"],
        "takeaways": ["适合作为人物关系和知识传播网络的参照", "强调元数据、网络和地图的联动分析"],
    },
    {
        "id": "transcribe-bentham",
        "title": "Transcribe Bentham",
        "url": "https://blogs.ucl.ac.uk/transcribe-bentham/",
        "organization": "University College London",
        "description": "面向边沁手稿的众包转写项目，展示了学术众包、手稿转写和文本校验流程。",
        "scenarios": ["古籍整理", "档案开发", "数字人文教学"],
        "methods": ["文本挖掘"],
        "technologies": ["OCR", "知识表示"],
        "tools": ["Omeka"],
        "data_objects": ["图像", "文本", "档案"],
        "takeaways": ["适合说明众包转写和人工校验机制", "可作为扫描版资料进入结构化文本流程的案例"],
    },
    {
        "id": "linked-jazz",
        "title": "Linked Jazz",
        "url": "https://linkedjazz.org/",
        "organization": "Pratt Institute 等",
        "description": "用关联数据和口述史资料揭示爵士乐人物关系网络的项目。",
        "scenarios": ["文化遗产", "文献分析", "项目展示"],
        "methods": ["关系抽取", "社会网络分析", "知识图谱"],
        "technologies": ["知识表示", "图数据库"],
        "tools": ["Gephi", "Neo4j"],
        "data_objects": ["人物", "文本", "音频", "元数据"],
        "takeaways": ["非常适合人物关系研究和可视化", "可说明从访谈文本到关系网络的转换路径"],
    },
    {
        "id": "orbis-stanford",
        "title": "ORBIS: The Stanford Geospatial Network Model of the Roman World",
        "url": "https://orbis.stanford.edu/",
        "organization": "Stanford University",
        "description": "罗马世界交通网络和地理成本模型，用于展示历史 GIS、路径模拟和空间分析。",
        "scenarios": ["历史地图", "文献分析"],
        "methods": ["空间分析", "时空分析", "数据可视化"],
        "technologies": ["GIS"],
        "tools": ["QGIS", "Python"],
        "data_objects": ["地图", "地点", "时间"],
        "takeaways": ["适合作为历史路线、距离、成本和可达性分析案例", "强调模型假设和可视化解释"],
    },
    {
        "id": "recogito-pelagios",
        "title": "Recogito / Pelagios Network",
        "url": "https://recogito.pelagios.org/",
        "organization": "Pelagios Network",
        "description": "面向文本、表格和地图的地名标注与关联开放数据工具。",
        "scenarios": ["历史地图", "档案开发", "文化遗产"],
        "methods": ["命名实体识别", "空间分析", "知识图谱"],
        "technologies": ["GIS", "知识表示"],
        "tools": ["Recogito", "QGIS"],
        "data_objects": ["文本", "地图", "地点", "元数据"],
        "takeaways": ["适合从文本中抽取地名并连接地图", "可作为低代码标注和空间关联案例"],
    },
    {
        "id": "slave-voyages",
        "title": "Slave Voyages",
        "url": "https://www.slavevoyages.org/",
        "organization": "Slave Voyages Consortium",
        "description": "跨大西洋奴隶贸易数据库，结合档案数据、地图、统计和可视化展示。",
        "scenarios": ["档案开发", "历史地图", "文献分析"],
        "methods": ["文献计量", "空间分析", "数据可视化"],
        "technologies": ["GIS", "关系型数据库"],
        "tools": ["Python", "Tableau"],
        "data_objects": ["档案", "地图", "表格", "时间"],
        "takeaways": ["适合说明历史档案数据库和可视化公众服务", "可参考其检索、地图和统计叙事结构"],
    },
    {
        "id": "six-degrees-francis-bacon",
        "title": "Six Degrees of Francis Bacon",
        "url": "https://www.sixdegreesoffrancisbacon.com/",
        "organization": "Carnegie Mellon University 等",
        "description": "早现代英国人物社会网络重建项目，适合人物关系推断和网络可视化参照。",
        "scenarios": ["文学研究", "文献分析"],
        "methods": ["社会网络分析", "关系抽取", "数据可视化"],
        "technologies": ["知识表示", "图数据库"],
        "tools": ["Gephi", "Python"],
        "data_objects": ["人物", "文本", "元数据"],
        "takeaways": ["适合人物关系图谱和关系可信度展示", "可作为网络证据解释的案例"],
    },
    {
        "id": "digital-dunhuang",
        "title": "数字敦煌",
        "url": "https://www.e-dunhuang.com/",
        "organization": "敦煌研究院",
        "description": "敦煌石窟数字资源开放平台，展示文化遗产图像采集、资源库建设和公众传播。",
        "scenarios": ["文化遗产", "项目展示", "图书馆服务"],
        "methods": ["数据可视化", "资源关联聚合"],
        "technologies": ["三维建模", "关系型数据库"],
        "tools": ["Omeka", "ECharts"],
        "data_objects": ["图像", "档案", "元数据"],
        "takeaways": ["适合文化遗产数字化和公众展示参照", "强调高质量图像资源、元数据和交互体验"],
    },
    {
        "id": "cbdb",
        "title": "China Biographical Database Project",
        "url": "https://projects.iq.harvard.edu/cbdb",
        "organization": "Harvard University / Academia Sinica / Peking University",
        "description": "中国历史人物传记资料数据库，可支持人物、时间、地点、职官和关系研究。",
        "scenarios": ["文献分析", "历史地图", "文学研究"],
        "methods": ["社会网络分析", "空间分析", "知识图谱"],
        "technologies": ["关系型数据库", "GIS"],
        "tools": ["Python", "QGIS", "Gephi"],
        "data_objects": ["人物", "地点", "时间", "元数据"],
        "takeaways": ["适合历史人物关系和时空分布研究", "可作为结构化人物数据库使用模式参照"],
    },
]


class OnlineCaseService:
    def recommend_cases(
        self,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        limit: int = 6,
    ) -> list[OnlineCaseRead]:
        query_terms: set[str] = set()
        for entity in parsed_entities:
            query_terms.add(entity.name)
        for plan in plans:
            query_terms.add(plan.method.name)
            query_terms.update(item.name for item in plan.technologies)
            query_terms.update(item.name for item in plan.tools)

        rows: list[OnlineCaseRead] = []
        for case in ONLINE_CASES:
            score = self._score(case, query_terms)
            if score:
                rows.append(OnlineCaseRead(**case, score=score))
        rows.sort(key=lambda item: item.score, reverse=True)
        return rows[:limit]

    def list_cases(self) -> list[OnlineCaseRead]:
        return [OnlineCaseRead(**case) for case in ONLINE_CASES]

    def _score(self, case: dict, query_terms: set[str]) -> int:
        score = 0
        weighted_fields = [
            ("methods", 18),
            ("tools", 16),
            ("technologies", 14),
            ("scenarios", 12),
            ("data_objects", 10),
        ]
        for field, weight in weighted_fields:
            score += sum(weight for value in case.get(field, []) if value in query_terms)
        text = f"{case['title']} {case['description']} {' '.join(case.get('takeaways', []))}"
        score += sum(6 for value in query_terms if value and value in text)
        return score


online_case_service = OnlineCaseService()

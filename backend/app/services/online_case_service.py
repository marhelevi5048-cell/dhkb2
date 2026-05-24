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
    {
        "id": "perseus-digital-library",
        "title": "Perseus Digital Library",
        "url": "https://www.perseus.tufts.edu/",
        "organization": "Tufts University",
        "description": "面向古典学和人文学科的数字文本库，长期探索文本、词汇、注释、链接和开放数据的组合方式。",
        "scenarios": ["古籍整理", "文学研究", "数字人文教学"],
        "methods": ["文本挖掘", "知识组织", "数据可视化"],
        "technologies": ["NLP", "知识表示"],
        "tools": ["Python"],
        "data_objects": ["文本", "作品", "元数据"],
        "keywords": ["数字图书馆", "古典文本", "语料库", "开放数据", "文本注释", "文本检索"],
        "takeaways": ["适合说明数字文本库如何支持阅读、检索和研究", "可参考其文本、词典、注释和开放数据的联动方式"],
    },
    {
        "id": "chinese-text-project",
        "title": "Chinese Text Project",
        "url": "https://ctext.org/",
        "organization": "Chinese Text Project",
        "description": "先秦至后世中文典籍开放文本库，适合作为中文古籍检索、语料分析和文本关联利用的案例。",
        "scenarios": ["古籍整理", "文学研究", "数字人文教学"],
        "methods": ["文本挖掘", "词频分析", "知识组织"],
        "technologies": ["NLP", "关系型数据库"],
        "tools": ["Python", "Voyant Tools"],
        "data_objects": ["文本", "古籍文本", "作品", "元数据"],
        "keywords": ["古籍", "中文典籍", "语料库", "文本检索", "API", "开放文本"],
        "takeaways": ["适合中文古籍课程或文本分析的入门案例", "可说明开放文本库如何支持检索、导出和二次分析"],
    },
    {
        "id": "china-historical-gis",
        "title": "China Historical GIS",
        "url": "https://chgis.fas.harvard.edu/",
        "organization": "Harvard University / Fudan University",
        "description": "中国历史地理信息系统项目，围绕历史行政区、地名和空间边界构建可复用的历史 GIS 数据。",
        "scenarios": ["历史地图", "档案开发", "文献分析"],
        "methods": ["空间分析", "时空分析", "知识组织"],
        "technologies": ["GIS", "关系型数据库"],
        "tools": ["QGIS", "ArcGIS", "Python"],
        "data_objects": ["地点", "地图", "时间", "元数据"],
        "keywords": ["历史GIS", "地名", "行政区划", "历史地理", "空间数据库", "地理编码"],
        "takeaways": ["适合说明历史地名和行政边界如何结构化", "可作为历史地图、地理编码和时空分析的数据组织参照"],
    },
    {
        "id": "pleiades",
        "title": "Pleiades",
        "url": "https://pleiades.stoa.org/",
        "organization": "Institute for the Study of the Ancient World / Ancient World Mapping Center",
        "description": "古代世界地名开放知识库，把地点、名称、来源和坐标组织成可复用的地名图谱。",
        "scenarios": ["历史地图", "古籍整理", "文化遗产"],
        "methods": ["空间分析", "知识图谱", "知识组织"],
        "technologies": ["GIS", "知识表示"],
        "tools": ["QGIS", "Recogito"],
        "data_objects": ["地点", "地图", "元数据"],
        "keywords": ["地名库", "gazetteer", "Linked Open Data", "地理实体", "古代地理", "开放许可"],
        "takeaways": ["适合作为地名本体和地点证据组织的案例", "可借鉴其把地名、坐标、来源和变体名称分开管理的做法"],
    },
    {
        "id": "world-historical-gazetteer",
        "title": "World Historical Gazetteer",
        "url": "https://www.whgazetteer.org/",
        "organization": "University of Pittsburgh World History Center",
        "description": "面向世界历史的地名汇聚和对齐平台，支持地点集合、地名变体、数据集发布和地名消歧。",
        "scenarios": ["历史地图", "数字人文教学", "档案开发"],
        "methods": ["空间分析", "时空分析", "知识图谱"],
        "technologies": ["GIS", "知识表示"],
        "tools": ["QGIS", "Python"],
        "data_objects": ["地点", "地图", "元数据", "表格"],
        "keywords": ["地名对齐", "地名消歧", "Linked Places", "空间人文", "历史地理", "数据集发布"],
        "takeaways": ["适合说明地名不是单一坐标，而是有名称变体、时间和来源的知识对象", "可用于地名表清洗、对齐和发布流程设计"],
    },
    {
        "id": "photogrammar",
        "title": "Photogrammar",
        "url": "https://photogrammar.org/",
        "organization": "Yale University / University of Richmond",
        "description": "围绕 FSA-OWI 历史照片集合构建检索、地图和可视化界面，适合图像档案和空间叙事研究。",
        "scenarios": ["文化遗产", "历史地图", "项目展示"],
        "methods": ["空间分析", "数据可视化", "交互式可视化"],
        "technologies": ["GIS", "关系型数据库"],
        "tools": ["D3.js", "Python"],
        "data_objects": ["图像", "地点", "时间", "元数据"],
        "keywords": ["历史照片", "图像档案", "交互地图", "公共人文", "可视化叙事"],
        "takeaways": ["适合图像资料、照片档案和地图联动展示", "强调把大规模图像集合看作可分析的数据集"],
    },
    {
        "id": "digital-yoknapatawpha",
        "title": "Digital Yoknapatawpha",
        "url": "https://www.digitalyoknapatawpha.org/",
        "organization": "University of Virginia",
        "description": "围绕福克纳小说中的人物、地点、事件和时间构建文学数据库和交互式地图。",
        "scenarios": ["文学研究", "历史地图", "数字人文教学"],
        "methods": ["文本挖掘", "空间分析", "数据可视化"],
        "technologies": ["GIS", "关系型数据库"],
        "tools": ["D3.js", "Python"],
        "data_objects": ["作品", "人物", "地点", "事件", "时间"],
        "keywords": ["文学地图", "叙事空间", "人物事件", "时间线", "深度地图", "文本标注"],
        "takeaways": ["适合文学作品中的人物、地点和事件建模", "可参考其把文本细读结果转成结构化数据和交互展示的方式"],
    },
    {
        "id": "europeana",
        "title": "Europeana Collections",
        "url": "https://www.europeana.eu/en/collections",
        "organization": "Europeana Foundation",
        "description": "欧洲数字文化遗产聚合平台，按主题、时期、机构和对象类型组织图像、文本、音频和视频资源。",
        "scenarios": ["文化遗产", "图书馆服务", "项目展示"],
        "methods": ["资源关联聚合", "数据可视化", "知识组织"],
        "technologies": ["关系型数据库", "知识表示"],
        "tools": ["OpenRefine", "Omeka"],
        "data_objects": ["图像", "文本", "音频", "视频", "元数据"],
        "keywords": ["GLAM", "文化遗产聚合", "元数据聚合", "主题馆藏", "开放馆藏"],
        "takeaways": ["适合说明多机构资源聚合和主题化展示", "可参考其按主题、时代、机构和对象类型组织入口"],
    },
    {
        "id": "dpla",
        "title": "Digital Public Library of America",
        "url": "https://dp.la/",
        "organization": "Digital Public Library of America",
        "description": "美国开放文化资源聚合平台，整合图像、文本、视频和声音，并提供展览和教学用原始资料集。",
        "scenarios": ["图书馆服务", "档案开发", "数字人文教学"],
        "methods": ["资源关联聚合", "知识组织", "数据可视化"],
        "technologies": ["关系型数据库", "知识表示"],
        "tools": ["OpenRefine", "Omeka"],
        "data_objects": ["图像", "文本", "视频", "音频", "元数据"],
        "keywords": ["开放馆藏", "Primary Source Sets", "数字图书馆", "文化遗产聚合", "教学资料"],
        "takeaways": ["适合图书馆和档案资源平台设计", "可借鉴其检索、主题浏览、线上展览和教学资料组织方式"],
    },
    {
        "id": "trove",
        "title": "Trove",
        "url": "https://trove.nla.gov.au/",
        "organization": "National Library of Australia",
        "description": "澳大利亚国家级文化遗产检索平台，整合报纸、图片、手稿、地图、网页档案和多机构馆藏。",
        "scenarios": ["图书馆服务", "档案开发", "文献分析"],
        "methods": ["资源关联聚合", "文本挖掘", "数据可视化"],
        "technologies": ["OCR", "关系型数据库"],
        "tools": ["OpenRefine", "Python"],
        "data_objects": ["文本", "档案", "图像", "地图", "元数据"],
        "keywords": ["报纸OCR", "国家图书馆", "馆藏聚合", "公众参与", "文化遗产平台"],
        "takeaways": ["适合说明报纸、档案和多机构馆藏如何进入统一检索", "可借鉴其公众服务、数据质量和长期维护思路"],
    },
    {
        "id": "nypl-digital-collections",
        "title": "NYPL Digital Collections",
        "url": "https://digitalcollections.nypl.org/",
        "organization": "The New York Public Library",
        "description": "纽约公共图书馆数字馆藏平台，提供图像、地图、手稿、视频等资源，并开放机器可读 API。",
        "scenarios": ["图书馆服务", "档案开发", "文化遗产"],
        "methods": ["资源关联聚合", "知识组织", "数据可视化"],
        "technologies": ["关系型数据库", "知识表示"],
        "tools": ["OpenRefine", "Python"],
        "data_objects": ["图像", "地图", "档案", "元数据"],
        "keywords": ["API", "数字馆藏", "公共领域", "机器可读", "图像资料", "地图资料"],
        "takeaways": ["适合需要从公开馆藏获取图像和元数据的项目", "可参考其数字对象、元数据和 API 的组织方式"],
    },
    {
        "id": "smithsonian-3d",
        "title": "Smithsonian 3D Digitization",
        "url": "https://3d.si.edu/",
        "organization": "Smithsonian Institution",
        "description": "史密森尼 3D 数字化项目，提供博物馆藏品的三维模型浏览、研究和再利用案例。",
        "scenarios": ["文化遗产", "项目展示", "数字人文教学"],
        "methods": ["数据可视化", "交互式可视化", "资源关联聚合"],
        "technologies": ["三维建模", "XR"],
        "tools": ["Three.js"],
        "data_objects": ["图像", "视频", "元数据"],
        "keywords": ["3D", "三维扫描", "数字孪生", "博物馆藏品", "XR", "虚拟展示"],
        "takeaways": ["适合非遗、博物馆和物质文化遗产展示", "可借鉴其把三维模型、元数据和公众交互结合的方式"],
    },
    {
        "id": "programming-historian",
        "title": "Programming Historian",
        "url": "https://programminghistorian.org/",
        "organization": "ProgHist Ltd",
        "description": "面向人文学者的同行评审数字方法教程平台，覆盖文本分析、数据清洗、可视化、GIS 和网络分析等主题。",
        "scenarios": ["数字人文教学", "文献分析", "项目展示"],
        "methods": ["文本挖掘", "空间分析", "社会网络分析", "数据可视化"],
        "technologies": ["NLP", "GIS", "RAG"],
        "tools": ["Python", "R", "OpenRefine", "QGIS", "Gephi"],
        "data_objects": ["文本", "表格", "地图", "元数据"],
        "keywords": ["教程", "课程作业", "方法教学", "工作流", "新手友好", "同行评审"],
        "takeaways": ["适合给学生补充可操作方法和工具教程", "可作为方案中实施步骤和学习资源的稳定参考"],
    },
    {
        "id": "lincs",
        "title": "LINCS: Linked Infrastructure for Networked Cultural Scholarship",
        "url": "https://www.lincsproject.ca/",
        "organization": "University of Guelph / Canadian cultural research partners",
        "description": "加拿大文化研究关联开放数据基础设施，强调把历史、文学、音乐、表演等数据转换并互联为机器可处理资源。",
        "scenarios": ["文化遗产", "文献分析", "项目展示"],
        "methods": ["知识图谱", "知识组织", "关系抽取"],
        "technologies": ["知识表示", "图数据库"],
        "tools": ["Neo4j", "OpenRefine"],
        "data_objects": ["文本", "元数据", "人物", "机构", "作品"],
        "keywords": ["Linked Open Data", "语义网", "本体", "文化数据", "关联数据", "知识基础设施"],
        "takeaways": ["适合说明本体、关联开放数据和知识图谱基础设施", "可借鉴其把多学科文化资料互联、溯源和开放发布的思路"],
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
        if not rows:
            return [OnlineCaseRead(**case, score=1) for case in ONLINE_CASES[:limit]]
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
            ("keywords", 8),
        ]
        for field, weight in weighted_fields:
            score += sum(weight for value in case.get(field, []) if self._matches(value, query_terms))
        text = f"{case['title']} {case['description']} {' '.join(case.get('takeaways', []))}"
        normalized_text = self._normalize(text)
        score += sum(6 for value in query_terms if value and self._normalize(value) in normalized_text)
        return score

    def _matches(self, value: str, query_terms: set[str]) -> bool:
        normalized_value = self._normalize(value)
        for term in query_terms:
            normalized_term = self._normalize(term)
            if not normalized_term:
                continue
            if normalized_term == normalized_value:
                return True
            if normalized_term in normalized_value or normalized_value in normalized_term:
                return True
        return False

    def _normalize(self, value: str) -> str:
        return str(value or "").casefold().replace(" ", "").replace("-", "")


online_case_service = OnlineCaseService()

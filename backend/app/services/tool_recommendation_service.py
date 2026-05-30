from __future__ import annotations

from dataclasses import dataclass, field

from app.schemas.tool_recommendation import (
    ResearchTaskProfile,
    ToolRecommendationItem,
    ToolRecommendationRequest,
    ToolRecommendationResponse,
    ToolScoreBreakdown,
)
from app.services.evaluation_service import get_evaluation_framework


@dataclass(frozen=True)
class ToolProfile:
    name: str
    scenarios: list[str]
    methods: list[str]
    data_objects: list[str]
    outputs: list[str]
    difficulty: str
    cost: str
    platform: list[str]
    language_support: list[str]
    limitations: list[str]
    aliases: list[str] = field(default_factory=list)


BUILTIN_TOOLS: list[ToolProfile] = [
    ToolProfile("Voyant Tools", ["文本分析", "语料探索", "历史话语研究"], ["词频统计", "关键词分析", "共现分析", "趋势分析", "文本挖掘"], ["文本", "语料库", "历史报刊文本", "中文文本"], ["词云", "趋势图", "关键词表", "共现图"], "low", "free", ["web"], ["English", "partially Chinese"], ["中文分词能力有限", "复杂模型和批量自动化支持不足"]),
    ToolProfile("AntConc", ["文本分析", "语料探索"], ["词频统计", "关键词分析", "搭配分析", "语境索引"], ["文本", "语料库", "中文文本"], ["关键词表", "词频表", "语境索引"], "low", "free", ["desktop"], ["English", "Chinese text with preprocessing"], ["需要先整理纯文本语料", "可视化能力较弱"]),
    ToolProfile("Python + jieba", ["中文文本分析", "历史话语研究", "批量文本处理"], ["中文分词", "关键词分析", "词频统计", "趋势分析", "文本清洗"], ["中文文本", "历史报刊文本", "OCR 文本"], ["关键词表", "趋势图", "清洗文本", "统计结果"], "medium", "free", ["code"], ["Chinese"], ["需要一定 Python 基础", "分词词典需要按研究对象调整"], ["Python + HanLP", "Python 文本处理工具"]),
    ToolProfile("Python + HanLP", ["中文文本分析", "实体识别", "批量文本处理"], ["中文分词", "命名实体识别", "关键词分析", "文本清洗"], ["中文文本", "历史报刊文本", "OCR 文本"], ["实体表", "关键词表", "清洗文本"], "medium", "free", ["code"], ["Chinese"], ["环境配置和模型选择有一定门槛"]),
    ToolProfile("Gephi", ["网络分析", "人物关系分析", "知识图谱可视化"], ["共现网络分析", "社会网络分析", "网络可视化"], ["关系表", "人物共现数据", "节点边数据"], ["网络图", "社群划分", "中心性指标"], "medium", "free", ["desktop"], ["language neutral"], ["需要先整理节点和边表", "统计建模能力有限"]),
    ToolProfile("Python + NetworkX", ["网络分析", "人物关系分析", "可复现实验"], ["社会网络分析", "中心性分析", "共现网络分析", "网络建模"], ["关系表", "节点边数据"], ["网络指标", "网络图", "分析脚本"], "high", "free", ["code"], ["language neutral"], ["需要编程能力", "交互式可视化需要额外工具"]),
    ToolProfile("Palladio", ["网络分析", "空间分析", "历史数据探索"], ["关系可视化", "地图展示", "时间线分析"], ["表格数据", "关系表", "地名数据"], ["关系图", "地图", "时间线"], "low", "free", ["web"], ["language neutral"], ["适合探索性展示，不适合复杂统计分析"]),
    ToolProfile("QGIS", ["空间分析", "历史地理研究", "地图展示"], ["GIS 空间分析", "地图可视化", "空间叠加分析"], ["地名数据", "坐标数据", "空间数据", "表格数据"], ["地图", "空间分析结果", "专题图"], "medium", "free", ["desktop"], ["language neutral"], ["需要地理编码和空间数据整理"]),
    ToolProfile("ArcGIS", ["空间分析", "历史地理研究", "专业制图"], ["GIS 空间分析", "地图可视化", "空间叠加分析"], ["地名数据", "坐标数据", "空间数据"], ["地图", "空间分析结果", "专题图"], "medium", "paid", ["desktop", "web"], ["language neutral"], ["商业授权成本较高"]),
    ToolProfile("OpenRefine", ["数据清洗", "元数据整理", "档案整理"], ["数据清洗", "聚类合并", "格式规范化", "批量转换"], ["表格数据", "元数据", "OCR 文本"], ["清洗表格", "规范化元数据"], "low", "free", ["desktop", "web"], ["language neutral"], ["不适合直接做复杂文本分析或地图分析"]),
    ToolProfile("Omeka", ["数字展览", "档案整理", "元数据管理"], ["元数据管理", "数字收藏发布", "主题标签"], ["图片", "档案图像", "元数据", "展览对象"], ["数字展览", "收藏数据库", "元数据记录"], "medium", "free_or_low", ["web"], ["language neutral"], ["需要部署或使用托管服务", "分析能力弱于专门统计工具"]),
    ToolProfile("Tropy", ["档案整理", "图片管理", "元数据管理"], ["图片整理", "元数据管理", "主题标签"], ["档案图像", "图片", "元数据"], ["图片资料库", "标签体系", "研究笔记"], "low", "free", ["desktop"], ["language neutral"], ["偏资料管理，不直接完成复杂分析"]),
    ToolProfile("Recogito", ["文本标注", "地名识别", "实体标注"], ["文本标注", "实体识别", "地名标注"], ["文本", "地名数据", "图片"], ["标注数据", "实体表", "地图线索"], "low", "free_or_low", ["web"], ["language neutral"], ["项目状态和在线服务可用性需要使用前确认"]),
    ToolProfile("Transkribus", ["OCR", "手稿识别", "古籍整理", "档案整理"], ["OCR", "版面识别", "文本转写", "文本清洗"], ["扫描图像", "古籍图片", "档案图像", "手稿图像"], ["可分析文本", "转写文本", "版面识别结果"], "medium", "free_or_low", ["web", "desktop"], ["multiple languages"], ["高质量批量识别可能需要训练模型或付费额度"], ["OCR 工具"]),
]


class ToolRecommendationService:
    def recommend(self, request: ToolRecommendationRequest) -> ToolRecommendationResponse:
        task_profile = self.parse_research_task(request)
        ranked = [self.score_tool(task_profile, tool) for tool in self.retrieve_candidate_tools(task_profile)]
        ranked.sort(key=lambda item: item.score, reverse=True)
        top_k = ranked[: request.top_k]
        for index, item in enumerate(top_k, start=1):
            item.rank = index
        return ToolRecommendationResponse(
            task_profile=task_profile,
            top_recommendation=top_k[0] if top_k else None,
            alternatives=top_k[1:],
            all_ranked_tools=top_k,
            evaluation_framework=get_evaluation_framework(),
        )

    def parse_research_task(self, request: ToolRecommendationRequest) -> ResearchTaskProfile:
        text = request.query.strip()
        lowered = text.lower()
        constraints = {
            "skill_level": request.constraints.get("skill_level", "beginner_or_medium"),
            "cost": request.constraints.get("cost", "free_or_low"),
            "language": request.constraints.get("language", "Chinese"),
        }
        if "免费" in text or "开源" in text or "低成本" in text or "free" in lowered:
            constraints["cost"] = "free_or_low"
        if "不编程" in text or "少代码" in text or "初学" in text or "入门" in text:
            constraints["skill_level"] = "beginner"

        return ResearchTaskProfile(
            research_object=self._keyword_hits(text, {
                "晚清报刊": ["晚清", "报刊", "铁路"],
                "人物关系": ["人物", "共现", "关系"],
                "历史地图与空间变化": ["地图", "空间", "城市", "商铺", "地理"],
                "历史档案图像": ["档案", "图片", "图像", "照片"],
                "扫描古籍": ["古籍", "扫描", "手稿"],
            }) or [text[:80]],
            data_objects=self._keyword_hits(text, {
                "历史报刊文本": ["报刊", "舆论", "话语"],
                "中文文本": ["中文", "文本", "小说", "古籍"],
                "人物共现数据": ["人物", "共现", "关系"],
                "地名数据": ["地名", "地图", "空间", "坐标", "城市"],
                "档案图像": ["档案", "图片", "图像", "照片"],
                "扫描图像": ["扫描", "ocr", "OCR", "古籍"],
                "元数据": ["元数据", "标签", "主题"],
                "表格数据": ["表格", "csv", "CSV"],
            }) or ["待识别材料"],
            scenario=self._keyword_hits(text, {
                "文本分析": ["文本", "关键词", "词频", "话语", "舆论"],
                "历史话语研究": ["话语", "舆论", "晚清"],
                "网络分析": ["网络", "关系", "共现"],
                "空间分析": ["空间", "地图", "地理", "分布"],
                "档案整理": ["档案", "整理", "图像", "元数据"],
                "OCR": ["OCR", "ocr", "扫描", "转成可分析文本"],
                "数字展览": ["展览", "发布", "展示"],
            }) or ["数字人文研究"],
            methods=self._keyword_hits(text, {
                "关键词分析": ["关键词"],
                "词频统计": ["词频"],
                "趋势分析": ["趋势", "变化"],
                "共现网络分析": ["共现", "关系", "网络"],
                "社会网络分析": ["人物关系", "网络"],
                "GIS 空间分析": ["空间", "地图", "分布"],
                "地图可视化": ["地图", "展示在地图"],
                "元数据管理": ["元数据", "标签"],
                "OCR": ["OCR", "ocr", "扫描", "转写"],
                "文本清洗": ["清洗", "整理"],
            }) or ["探索性分析"],
            outputs=self._keyword_hits(text, {
                "趋势图": ["趋势", "变化"],
                "关键词表": ["关键词"],
                "网络图": ["网络", "关系"],
                "地图": ["地图"],
                "清洗文本": ["清洗", "可分析文本"],
                "元数据记录": ["元数据", "标签"],
                "数字展览": ["展览"],
            }) or ["研究方案"],
            constraints=constraints,
        )

    def retrieve_candidate_tools(self, task_profile: ResearchTaskProfile) -> list[ToolProfile]:
        scored = []
        for tool in BUILTIN_TOOLS:
            hits = (
                self._overlap_count(task_profile.scenario, tool.scenarios) * 3
                + self._overlap_count(task_profile.methods, tool.methods) * 3
                + self._overlap_count(task_profile.data_objects, tool.data_objects) * 2
                + self._overlap_count(task_profile.outputs, tool.outputs)
            )
            scored.append((hits, tool.name, tool))
        scored.sort(key=lambda item: (-item[0], item[1]))
        candidates = [tool for hits, _, tool in scored if hits > 0]
        for _, _, tool in scored:
            if len(candidates) >= 8:
                break
            if tool not in candidates:
                candidates.append(tool)
        return candidates

    def score_tool(self, task_profile: ResearchTaskProfile, tool: ToolProfile) -> ToolRecommendationItem:
        breakdown = ToolScoreBreakdown(
            scenario_score=self._match_score(task_profile.scenario, tool.scenarios),
            method_score=self._match_score(task_profile.methods, tool.methods),
            data_score=self._match_score(task_profile.data_objects, tool.data_objects),
            usability_score=self._usability_score(task_profile, tool),
            evidence_score=0,
            constraint_score=self._constraint_score(task_profile, tool),
        )
        total_score = (
            0.30 * breakdown.scenario_score
            + 0.25 * breakdown.method_score
            + 0.15 * breakdown.data_score
            + 0.10 * breakdown.usability_score
            + 0.10 * breakdown.evidence_score
            + 0.10 * breakdown.constraint_score
        )
        return ToolRecommendationItem(
            name=tool.name,
            rank=0,
            score=round(total_score, 2),
            score_breakdown=breakdown,
            reason=self._reason(task_profile, tool, breakdown),
            suitable_for=tool.scenarios,
            methods=tool.methods,
            data_objects=tool.data_objects,
            outputs=tool.outputs,
            limitations=tool.limitations,
            evidence=[],
            evidence_note="当前知识库证据不足，结果主要来自内置数字人文工具画像 fallback。",
        )

    def _reason(self, task_profile: ResearchTaskProfile, tool: ToolProfile, breakdown: ToolScoreBreakdown) -> str:
        matched_methods = self._matches(task_profile.methods, tool.methods)[:3]
        matched_data = self._matches(task_profile.data_objects, tool.data_objects)[:2]
        matched_scenarios = self._matches(task_profile.scenario, tool.scenarios)[:2]
        return (
            f"{tool.name} 适合{', '.join(matched_scenarios) if matched_scenarios else '相关数字人文任务'}。"
            f"它支持{', '.join(matched_methods) if matched_methods else '基础分析流程'}，"
            f"可处理{', '.join(matched_data) if matched_data else '整理后的研究材料'}。"
            f"本次评分中场景匹配 {breakdown.scenario_score}、方法匹配 {breakdown.method_score}、数据匹配 {breakdown.data_score}。"
            f"需要注意：{tool.limitations[0]}。"
        )

    def _keyword_hits(self, text: str, mapping: dict[str, list[str]]) -> list[str]:
        return [label for label, keywords in mapping.items() if any(keyword in text for keyword in keywords)]

    def _match_score(self, required: list[str], supported: list[str]) -> int:
        if not required:
            return 60
        hits = self._overlap_count(required, supported)
        if hits <= 0:
            return 20
        return min(100, 45 + int(55 * hits / max(1, len(required))))

    def _overlap_count(self, required: list[str], supported: list[str]) -> int:
        return len(self._matches(required, supported))

    def _matches(self, required: list[str], supported: list[str]) -> list[str]:
        matches = []
        for left in required:
            for right in supported:
                if left and right and (left in right or right in left):
                    matches.append(left)
                    break
        return matches

    def _usability_score(self, task_profile: ResearchTaskProfile, tool: ToolProfile) -> int:
        if task_profile.constraints.get("skill_level") == "beginner":
            return {"low": 95, "medium": 70, "high": 40}.get(tool.difficulty, 70)
        return {"low": 90, "medium": 80, "high": 65}.get(tool.difficulty, 75)

    def _constraint_score(self, task_profile: ResearchTaskProfile, tool: ToolProfile) -> int:
        score = 75
        if task_profile.constraints.get("cost") == "free_or_low":
            score += 20 if tool.cost in {"free", "free_or_low"} else -35
        if task_profile.constraints.get("language") == "Chinese":
            if any("Chinese" in item or "中文" in item for item in tool.language_support):
                score += 5
        return max(0, min(100, score))


tool_recommendation_service = ToolRecommendationService()

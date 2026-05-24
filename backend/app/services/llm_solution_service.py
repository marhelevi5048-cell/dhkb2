from __future__ import annotations

from collections.abc import AsyncIterator

from app.schemas.knowledge import (
    EvidenceCard,
    GraphReasoningStep,
    KnowledgeEntityRead,
    OnlineCaseRead,
    RecommendationEvidence,
    RecommendationPlan,
    SolutionReportRequest,
    StructuredTechnologyRoute,
)
from app.services.llm_client_service import llm_client_service


class LlmSolutionService:
    """Use an external LLM to write a report from graph and RAG evidence."""

    async def generate_markdown(
        self,
        *,
        title: str,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        evidence_cards: list[EvidenceCard],
        online_cases: list[OnlineCaseRead],
        graph_reasoning: list[GraphReasoningStep],
        structured_route: StructuredTechnologyRoute,
    ) -> str | None:
        if not llm_client_service.current_config():
            return None

        system_prompt = (
            "你是数字人文技术与工具选型顾问。你必须基于用户问题、知识图谱路径、RAG 文献证据和案例资料生成方案。"
            "不要编造文献、作者、工具能力或不存在的证据。证据不足时要直接说明。"
            "用中文写，表达要让学生能读懂，但保持学术和工程上的准确。"
            "写作风格要像领域专家给学生做项目指导：先讲清材料怎么取、关系怎么抽、数据怎么建，再讲工具怎么组合。"
            "同时保留文档工程系统的可追溯性：说明证据来源、图谱推理和人工复核点。"
            "输出 Markdown，不要输出代码围栏，不要使用 **粗体** 这类强调符号。"
        )
        user_prompt = self._prompt(
            title=title,
            request=request,
            parsed_entities=parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            evidence_cards=evidence_cards,
            online_cases=online_cases,
            graph_reasoning=graph_reasoning,
            structured_route=structured_route,
        )
        config = llm_client_service.current_config()
        report_max_tokens = min((config.max_tokens if config else 4096), 3200)
        markdown = await llm_client_service.chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=report_max_tokens,
        )
        return self._clean_markdown(markdown)

    async def stream_markdown(
        self,
        *,
        title: str,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        evidence_cards: list[EvidenceCard],
        online_cases: list[OnlineCaseRead],
        graph_reasoning: list[GraphReasoningStep],
        structured_route: StructuredTechnologyRoute,
    ) -> AsyncIterator[str]:
        if not llm_client_service.current_config():
            return

        system_prompt = (
            "你是数字人文技术与工具选型顾问。你必须基于用户问题、知识图谱路径、RAG 文献证据和案例资料生成方案。"
            "不要编造文献、作者、工具能力或不存在的证据。证据不足时要直接说明。"
            "用中文写，表达要让学生能读懂，但保持学术和工程上的准确。"
            "写作风格要像领域专家给学生做项目指导：先讲清材料怎么取、关系怎么抽、数据怎么建，再讲工具怎么组合。"
            "同时保留文档工程系统的可追溯性：说明证据来源、图谱推理和人工复核点。"
            "输出 Markdown，不要输出代码围栏，不要使用 **粗体** 这类强调符号。"
        )
        user_prompt = self._prompt(
            title=title,
            request=request,
            parsed_entities=parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            evidence_cards=evidence_cards,
            online_cases=online_cases,
            graph_reasoning=graph_reasoning,
            structured_route=structured_route,
        )
        config = llm_client_service.current_config()
        report_max_tokens = min((config.max_tokens if config else 4096), 3200)
        async for chunk in llm_client_service.stream_chat(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            max_tokens=report_max_tokens,
        ):
            yield chunk

    def _prompt(
        self,
        *,
        title: str,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        evidence_cards: list[EvidenceCard],
        online_cases: list[OnlineCaseRead],
        graph_reasoning: list[GraphReasoningStep],
        structured_route: StructuredTechnologyRoute,
    ) -> str:
        return "\n\n".join(
            [
                f"请生成题为《{title}》的完整数字人文技术与工具选型方案。",
                "## 用户需求",
                f"研究任务：{request.question.strip()}",
                f"限制条件：{(request.constraints or '无').strip()}",
                f"面向对象：{request.audience or '数字人文课程或项目实践'}",
                "## 已识别实体",
                self._entity_lines(parsed_entities),
                "## 知识图谱推荐路径",
                self._plan_lines(plans),
                "## 基于图谱的推理过程",
                self._reasoning_lines(graph_reasoning),
                "## 已构造的结构化技术路线",
                self._structured_route_lines(structured_route),
                "## 压缩证据卡片",
                self._evidence_card_lines(evidence_cards),
                "## 本地 RAG 文献证据",
                self._evidence_lines(evidence_documents),
                "## 可参考线上案例",
                self._case_lines(online_cases),
                "## 输出要求",
                (
                    "请按以下标题组织 Markdown：\n"
                    "# 标题\n"
                    "## 一句话建议\n"
                    "## 研究对象与材料范围\n"
                    "## 重点抽取内容与关系类型\n"
                    "## 数据结构设计\n"
                    "## 推荐技术路线\n"
                    "## 技术组合与工具选择\n"
                    "## 网络分析与解释指标\n"
                    "## 通用实施步骤\n"
                    "## 预期成果\n"
                    "## 证据依据\n"
                    "## 风险与人工复核\n"
                    "## 研究问题收束建议\n"
                    "## 参考文献\n"
                    "要求：\n"
                    "1. 写法要像领域导师给学生的可执行指导，不要只写平台式说明，也不要堆砌技术名词。\n"
                    "2. 开头先给一句直接结论，再展开材料、方法、工具和证据。\n"
                    "3. “重点抽取内容与关系类型”必须给出具体可操作的实体类型、关系类型和常见来源；如果用户问题涉及地方志、历史人物、古籍、地图、博物馆、非遗、口述史或文献计量，要贴合该场景举例。\n"
                    "4. “数据结构设计”必须说明节点表/实体表、边表/关系表、证据字段和来源字段应该如何设计。\n"
                    f"5. “技术组合与工具选择”最多输出 {max(1, min(request.max_plans, 3))} 个方案，按方案一、方案二这种形式写；每个方案要包含工具链、适用场景和关键取舍，不要给分数。\n"
                    "6. “网络分析与解释指标”要说明可用的分析指标或解释方法，例如中心性、社群发现、共现关系、时空分布、主题/关键词等；没有网络任务时也要给出对应领域的解释指标。\n"
                    "7. “通用实施步骤”不是某个单独方案的专属步骤，要明确说明它适用于所有候选方案，执行时把工具替换为所选方案的工具链。\n"
                    "8. 每个工具推荐都要说明它在组合中的位置、适合条件和不适合条件。\n"
                    "9. 证据组织优先使用“压缩证据卡片”，完整原文片段只作为必要复核依据，不要在正文中大段堆叠原文。\n"
                    "10. 引用本地文献时使用 [1]、[2] 这种编号，编号必须来自下方文献证据；案例链接保留 Markdown 超链接。\n"
                    "11. 如果证据不足，不要假装确定；需要明确说明哪些部分来自本地证据，哪些只是通用方法建议。\n"
                    "12. 不要使用 **工具名** 这类粗体标记；列表每一项独占一行，不要把多个编号挤在同一段。\n"
                    "13. 总长度控制在 1600 到 2400 个汉字左右。"
                ),
            ]
        )

    def _entity_lines(self, entities: list[KnowledgeEntityRead]) -> str:
        if not entities:
            return "- 未命中明确实体。"
        return "\n".join(f"- {entity.entity_type}: {entity.name}" for entity in entities[:8])

    def _plan_lines(self, plans: list[RecommendationPlan]) -> str:
        if not plans:
            return "- 当前没有形成稳定的图谱推荐路径。"
        rows: list[str] = []
        for index, plan in enumerate(plans[:2], start=1):
            rows.extend(
                [
                    f"### 路线 {index}: {plan.method.name}",
                    f"- 得分：{plan.score}，完整度：{plan.completeness}",
                    f"- 技术：{self._names(item.name for item in plan.technologies[:4])}",
                    f"- 工具：{self._names(item.name for item in plan.tools[:5])}",
                    f"- 路径：{self._names(plan.path[:6])}",
                    f"- 约束匹配：{self._names(plan.constraint_matches)}",
                    f"- 推荐理由：{self._names(plan.reasons[:4])}",
                ]
            )
        return "\n".join(rows)

    def _reasoning_lines(self, steps: list[GraphReasoningStep]) -> str:
        if not steps:
            return "- 暂无图谱推理过程。"
        rows: list[str] = []
        for step in steps[:4]:
            rows.append(f"- {step.title}: {step.detail}")
            for item in step.items[:3]:
                rows.append(f"  - {item}")
        return "\n".join(rows)

    def _structured_route_lines(self, route: StructuredTechnologyRoute) -> str:
        rows = [
            f"- 项目目标：{route.project_goal}",
            f"- 数据材料：{self._names(route.data_materials)}",
            f"- 核心任务：{self._names(route.core_tasks)}",
            f"- 推荐方法：{self._names(route.recommended_methods)}",
            f"- 推荐工具：{self._names(route.recommended_tools)}",
            f"- 工具链组合：{self._names(route.tool_combinations)}",
            "- 候选方案：",
        ]
        if route.option_plans:
            for option in route.option_plans[:3]:
                rows.extend(
                    [
                        f"  - {option.title}",
                        f"    简要说明：{option.summary}",
                        f"    工具链：{option.toolchain}",
                        f"    适用场景：{option.suitable_for}",
                        f"    取舍：{self._names(option.tradeoffs)}",
                    ]
                )
        else:
            rows.append("  - 暂无稳定候选方案。")
        rows.append("- 通用工作步骤：适用于所有候选方案，执行时将工具替换为所选方案工具链。")
        rows.extend(f"  {index}. {step}" for index, step in enumerate(route.workflow_steps[:8], start=1))
        rows.append(f"- 预期成果：{self._names(route.expected_outputs)}")
        rows.append(f"- 风险：{self._names(route.risks)}")
        rows.append(f"- 替代方案：{self._names(route.alternatives)}")
        rows.append(
            "- 可追溯依据："
            + self._names(
                f"{link.label}:{link.title}"
                for link in route.evidence_links[:6]
            )
        )
        return "\n".join(rows)

    def _evidence_lines(self, docs: list[RecommendationEvidence]) -> str:
        if not docs:
            return "当前没有检索到本地文献证据。"
        rows: list[str] = []
        for index, doc in enumerate(docs[:4], start=1):
            authors = "，".join(doc.authors[:3])
            year = f"，{doc.publication_year}" if doc.publication_year else ""
            source = f"，{doc.source}" if doc.source else ""
            rows.append(f"[{index}] {authors + '，' if authors else ''}{doc.title}{source}{year}")
            for snippet in doc.evidence_texts[:1]:
                rows.append(f"- 证据片段：{self._shorten(snippet, 100)}")
        return "\n".join(rows)

    def _evidence_card_lines(self, cards: list[EvidenceCard]) -> str:
        if not cards:
            return "- 暂无压缩证据卡片。"
        rows: list[str] = []
        for card in cards[:5]:
            source = f"{card.source_label}：{card.source_title}"
            rows.append(
                f"- {card.role_label}｜{card.summary}｜来源：{source}｜置信度：{card.confidence}"
            )
        return "\n".join(rows)

    def _case_lines(self, cases: list[OnlineCaseRead]) -> str:
        if not cases:
            return "- 暂无匹配案例。"
        rows: list[str] = []
        for case in cases[:3]:
            rows.append(
                f"- [{case.title}]({case.url})：{case.description}；可借鉴：{self._names(case.takeaways[:3])}"
            )
        return "\n".join(rows)

    def _names(self, values) -> str:
        rows = [str(value) for value in values if str(value).strip()]
        return "、".join(rows) if rows else "暂无"

    def _shorten(self, value: str, limit: int) -> str:
        text = " ".join(str(value or "").split())
        if len(text) <= limit:
            return text
        return f"{text[:limit - 3]}..."

    def clean_markdown(self, value: str) -> str:
        return self._clean_markdown(value)

    def _clean_markdown(self, value: str) -> str:
        text = str(value or "").strip()
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            text = "\n".join(lines).strip()
        text = text.replace("**", "").replace("__", "")
        return text


llm_solution_service = LlmSolutionService()

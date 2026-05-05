from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.knowledge import (
    GraphReasoningStep,
    KnowledgeEntityRead,
    RecommendationEvidence,
    RecommendationPlan,
    SolutionAgentStep,
    SolutionReportRequest,
    SolutionReportResponse,
)
from app.services.online_case_service import online_case_service
from app.services.recommendation_service import recommendation_service


class SolutionAgentService:
    """Local agent that turns graph recommendations into a complete solution report.

    It deliberately does not depend on an external LLM. The agent pipeline is:
    requirement parsing -> graph recommendation -> evidence organization -> report synthesis.
    """

    async def generate(
        self,
        db: AsyncSession,
        request: SolutionReportRequest,
    ) -> SolutionReportResponse:
        recommendation = await recommendation_service.recommend(db, request)
        plans = recommendation.plans[: request.max_plans]
        evidence_documents = self._collect_evidence(plans)
        online_cases = online_case_service.recommend_cases(
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
        )
        title = self._title(request)
        summary = self._summary(request, plans)
        markdown = self._markdown(
            title=title,
            request=request,
            plans=plans,
            parsed_entities=recommendation.parsed_entities,
            evidence_documents=evidence_documents,
            online_cases=online_cases,
        )
        graph_reasoning = self._graph_reasoning(
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            online_cases=online_cases,
        )

        return SolutionReportResponse(
            title=title,
            summary=summary,
            markdown=markdown,
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            online_cases=online_cases,
            graph_reasoning=graph_reasoning,
            agent_steps=[
                SolutionAgentStep(
                    name="需求解析",
                    detail=f"识别出 {len(recommendation.parsed_entities)} 个问题、对象、方法或工具实体。",
                ),
                SolutionAgentStep(
                    name="图谱检索",
                    detail=f"从知识图谱中筛选 {len(plans)} 条方法-技术-工具路径。",
                ),
                SolutionAgentStep(
                    name="证据整理",
                    detail=f"汇总 {len(evidence_documents)} 篇本地文献和 {len(online_cases)} 个线上案例作为方案依据。",
                ),
                SolutionAgentStep(
                    name="方案生成",
                    detail="按需求理解、推荐路线、实施步骤、工具链、风险和参考文献组织文本。",
                ),
            ],
        )

    def _title(self, request: SolutionReportRequest) -> str:
        question = request.question.strip().replace("\n", " ")
        if len(question) <= 34:
            return f"{question}：数字人文技术与工具选型方案"
        return f"{question[:34]}...：数字人文技术与工具选型方案"

    def _summary(self, request: SolutionReportRequest, plans: list[RecommendationPlan]) -> str:
        if not plans:
            return "当前知识图谱没有找到足够完整的方法-技术-工具路径，建议扩充文献或调整需求描述。"
        best = plans[0]
        return (
            f"这类任务的重点不是先选复杂工具，而是先把研究对象和关系整理清楚。"
            f"建议以“{best.method.name}”作为组织思路，再选择少量易上手工具完成分析和展示。"
        )

    def _markdown(
        self,
        title: str,
        request: SolutionReportRequest,
        plans: list[RecommendationPlan],
        parsed_entities: list,
        evidence_documents: list[RecommendationEvidence],
        online_cases: list,
    ) -> str:
        best = plans[0] if plans else None
        if not best:
            return "\n\n".join(
                [
                    f"# {title}",
                    "当前知识库还没有找到足够合适的方案。建议把研究任务说得更具体一些，例如说明研究对象是人物、地点、文本、图像还是档案，以及希望最后得到关系图、地图、时间线还是文本分析结果。",
                ]
            )

        case_text = self._case_paragraph(online_cases)
        evidence_text = self._evidence_paragraph(evidence_documents)
        evidence_support_text = self._evidence_support_paragraph(evidence_documents)
        beginner_tools = self._plain_beginner_tools(best)
        advanced_tools = self._plain_advanced_tools(best)
        method_explain = self._method_use(best.method.name)
        data_objects = self._entity_names(parsed_entities, "data_object") or "相关文献、人物、地点、事件、文本或档案材料"
        problems = self._entity_names(parsed_entities, "problem") or "研究对象整理、关系发现和可视化表达"

        lines: list[str] = [
            f"# {title}",
            "",
            "## 研究目标",
            (
                f"本方案面向“{request.question.strip()}”这一任务。目标不是先罗列工具，"
                f"而是把研究对象、材料来源和分析关系整理清楚，再选择能够支撑分析和展示的工具。"
                f"从当前知识图谱看，这个需求主要涉及{problems}，适合以“{best.method.name}”作为核心方法。"
            ),
            "",
            "## 数据来源",
            (
                f"数据可以先来自本地已解析文献和你要研究的原始材料。系统已经把文献切分成片段，并抽取了对象、方法、技术和工具之间的关系。"
                f"在实际研究中，可以把{data_objects}整理成表格，记录材料来源、对象名称、出现位置、关系依据和备注。"
            ),
            "",
            "## 技术路线",
            (
                f"建议采用“材料整理 -> 实体抽取 -> 关系确认 -> 图谱建模 -> 可视化解释”的路线。"
                f"其中“{best.method.name}”的作用是：{method_explain}"
                f"关系不要只凭共同出现就直接下结论，最好给每条关系保留证据，例如来自哪篇文献、哪段材料、哪一次共同出现。"
            ),
            "",
            "## 工具选择",
            (
                f"如果是小型研究或初步展示，建议走轻量路线：先用表格整理实体和关系，再用{beginner_tools}完成网络图或可视化。"
                f"如果后续要做成可以长期维护的数据库或交互平台，再考虑加入{advanced_tools}。"
                f"这样可以先保证结果能做出来，再逐步提升系统化程度。"
            ),
            "",
            "## 实施步骤",
            (
                "1. 整理材料：把文献、档案、人物、地点、时间、事件等信息先放入表格。\n"
                "2. 确认实体：统一名称写法，避免同一个对象被拆成多个名称。\n"
                "3. 建立关系：给每条关系写清楚依据，标明关系来自哪篇文献或哪段材料。\n"
                f"4. 导入工具：把实体表和关系表导入{beginner_tools}，生成初步网络图。\n"
                "5. 解释结果：观察核心节点、关系密集区域和异常关系，并回到原始材料中验证。"
            ),
            "",
            "## 预期成果",
            (
                "一份完整成果至少应包括：整理后的数据表、关系说明、可视化图、主要发现、方法说明和参考依据。"
                "可视化不是最终目的，真正重要的是解释图中关系说明了什么，以及这些关系是否能被材料支持。"
            ),
            "",
            "## 文献证据",
            evidence_support_text,
            "",
            "## 参考案例",
            case_text,
            "",
            "## 参考文献",
            evidence_text,
            "",
            "## 使用时要小心的地方",
            (
                "自动抽取和可视化都只能提供辅助判断，不能替代研究者对材料的理解。"
                "如果原始材料是扫描版 PDF，需要先做文字识别，而且识别结果要检查。"
                "关系的命名也要尽量简单、稳定，例如“合作”“师生”“共同出现”“同一机构”，不要一开始就设计太复杂的分类。"
                "这样做出来的方案更容易被读者、导师或项目成员理解，也方便后续修改。"
            ),
        ]
        return "\n\n".join(lines)

    def _collect_evidence(self, plans: list[RecommendationPlan]) -> list[RecommendationEvidence]:
        by_id: dict[str, RecommendationEvidence] = {}
        for plan in plans:
            for doc in plan.evidence_documents:
                by_id[str(doc.document_id)] = doc
        return list(by_id.values())

    def _graph_reasoning(
        self,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        online_cases: list,
    ) -> list[GraphReasoningStep]:
        if not plans:
            return [
                GraphReasoningStep(
                    title="没有形成完整推理路径",
                    detail="当前需求没有在图谱中找到足够稳定的方法、技术和工具连接。可以补充更多文献，或把研究对象和目标说得更具体。",
                )
            ]

        best = plans[0]
        matched_items = [
            f"{self._entity_type_label(entity.entity_type)}：{entity.name}"
            for entity in parsed_entities[:6]
        ]
        method_items = [
            f"{plan.method.name}：{self._method_use(plan.method.name)}"
            for plan in plans[:3]
        ]
        graph_path_items = self._graph_path_items(best)
        evidence_items = [self._short_reference_text(doc) for doc in evidence_documents[:3]]
        case_items = [f"{case.title}：{case.description}" for case in online_cases[:2]]
        conclusion_items = [
            f"优先方法：{best.method.name}",
            f"入门工具：{self._plain_beginner_tools(best)}",
            f"后续扩展：{self._plain_advanced_tools(best)}",
        ]

        return [
            GraphReasoningStep(
                title="1. 先把你的需求转成图谱节点",
                detail="系统会先从问题描述和限制条件里识别研究对象、研究问题、方法或工具名称。",
                items=matched_items or ["没有命中明确节点，因此改用文献库里出现频率较高、关系较完整的路线。"],
            ),
            GraphReasoningStep(
                title="2. 再从这些节点寻找合适的方法",
                detail="如果需求节点和某个方法在文献图谱中经常共同出现，或存在明确关系，这个方法就会进入候选方案。",
                items=method_items,
            ),
            GraphReasoningStep(
                title="3. 沿着方法继续找到技术和工具",
                detail="系统不会只推荐一个方法名，而是继续查看这个方法在图谱中连接了哪些技术、哪些工具，判断它能不能落到实际操作上。",
                items=graph_path_items,
            ),
            GraphReasoningStep(
                title="4. 用本地文献和线上案例校验",
                detail="如果同一路线能在已解析论文和成熟数字人文案例中找到依据，它会比孤立出现的工具更可信。",
                items=[*evidence_items, *case_items] or ["当前没有找到足够直接的文献或案例证据。"],
            ),
            GraphReasoningStep(
                title="5. 最后形成推荐判断",
                detail="综合需求命中、图谱连接、工具可执行性和证据来源，系统把最稳妥的路线写成完整方案。",
                items=conclusion_items,
            ),
        ]

    def _graph_path_items(self, plan: RecommendationPlan) -> list[str]:
        items: list[str] = []
        technologies = [item.name for item in plan.technologies[:4]]
        tools = [item.name for item in plan.tools[:5]]
        if technologies:
            items.append(f"{plan.method.name} 可以连接到技术：{'、'.join(technologies)}")
        if tools:
            items.append(f"这些技术或方法进一步连接到工具：{'、'.join(tools)}")
        if plan.constraint_matches:
            items.append(f"限制条件匹配：{'；'.join(plan.constraint_matches[:4])}")
        if plan.reasons:
            items.append(f"推荐理由：{'；'.join(plan.reasons[:3])}")
        return items or ["当前路线只有方法节点，还需要更多文献来补足技术和工具关系。"]

    def _short_reference_text(self, doc: RecommendationEvidence) -> str:
        authors = "，".join(doc.authors[:2]) if doc.authors else ""
        if doc.authors and len(doc.authors) > 2:
            authors += "等"
        snippet = f"；证据片段：{doc.evidence_texts[0]}" if doc.evidence_texts else ""
        if authors:
            return f"{authors}：《{doc.title}》{snippet}"
        return f"《{doc.title}》{snippet}"

    def _entity_type_label(self, entity_type: str) -> str:
        labels = {
            "problem": "研究问题",
            "scenario": "应用场景",
            "data_object": "研究对象",
            "method": "方法",
            "technology": "技术",
            "tool": "工具",
            "theory": "理论",
            "outcome": "成果形式",
        }
        return labels.get(entity_type, entity_type)

    def _entity_text(self, entities: list[KnowledgeEntityRead]) -> str:
        if not entities:
            return "未命中明确实体，将按知识图谱高频路径推荐"
        labels = {
            "problem": "问题",
            "scenario": "场景",
            "data_object": "对象",
            "method": "方法",
            "technology": "技术",
            "tool": "工具",
            "theory": "理论",
            "outcome": "成果",
        }
        return "、".join(f"{labels.get(entity.entity_type, entity.entity_type)}：{entity.name}" for entity in entities)

    def _names(self, items: list) -> str:
        return "、".join(item.name for item in items) if items else "暂无明确推荐"

    def _list_text(self, items: list[str]) -> str:
        return "；".join(items) if items else "暂无"

    def _one_sentence(self, request: SolutionReportRequest, best: RecommendationPlan | None) -> str:
        if not best:
            return "目前还没有找到足够合适的方案，建议先把任务描述得更具体。"
        beginner = self._beginner_tools(best)
        advanced = self._advanced_tools(best)
        if advanced and advanced != beginner:
            tool_text = f"之后用 {beginner} 做出可展示成果；如果项目要继续扩展，再考虑 {advanced}"
        else:
            tool_text = f"之后使用 {beginner}"
        return (
            f"如果你要做“{request.question.strip()}”，建议先用“{best.method.name}”整理对象和关系，"
            f"{tool_text}。"
        )

    def _case_paragraph(self, online_cases: list) -> str:
        if not online_cases:
            return "目前没有匹配到特别接近的线上案例，因此这部分可以先以本地文献为主。"
        chosen = online_cases[:3]
        parts = []
        for case in chosen:
            parts.append(f"[{case.title}]({case.url})")
        return (
            "可以参考 "
            + "、".join(parts)
            + "。这些案例的共同点是：它们不是只展示一个漂亮页面，而是先把材料整理成清楚的数据，再用网络、地图或数据库把关系呈现出来。"
            "你的方案也可以借鉴这个思路，先保证数据和证据可靠，再考虑展示效果。"
        )

    def _evidence_paragraph(self, evidence_documents: list[RecommendationEvidence]) -> str:
        if not evidence_documents:
            return "当前没有找到直接对应的本地文献证据，建议继续补充相关文献后再生成方案。"
        references = [
            f"[{index}] {self._reference_text(doc)}"
            for index, doc in enumerate(evidence_documents[:5], start=1)
        ]
        return "\n".join(
            [
                "本地文献可以作为方案依据，优先参考以下几篇：",
                *references,
                "这些文献的作用不是让人直接照搬结论，而是帮助确认这种研究路线在数字人文研究中确实有依据。",
            ]
        )

    def _evidence_support_paragraph(self, evidence_documents: list[RecommendationEvidence]) -> str:
        rows: list[str] = []
        for index, doc in enumerate(evidence_documents[:4], start=1):
            if not doc.evidence_texts:
                continue
            rows.append(f"[{index}] 《{doc.title}》：{doc.evidence_texts[0]}")
        if not rows:
            return "当前推荐可以追溯到本地文献题名和图谱关系，但还没有整理出足够清楚的原文证据片段。建议继续扩充文献解析结果，或在文献详情页核对相关关系。"
        return "\n".join(
            [
                "下面这些片段说明，推荐路线不是只来自工具名称，而是来自文献中出现的方法、技术、工具及其关系：",
                *rows,
            ]
        )

    def _reference_text(self, doc: RecommendationEvidence) -> str:
        authors = "，".join(doc.authors[:3]) if doc.authors else ""
        if doc.authors and len(doc.authors) > 3:
            authors += "等"
        title = doc.title.rstrip("。.")
        source = (doc.source or "").strip().rstrip("。.")
        year = str(doc.publication_year) if doc.publication_year else ""

        if authors and source and year:
            return f"{authors}. {title}[J]. {source}, {year}."
        if authors and source:
            return f"{authors}. {title}[J]. {source}."
        if authors and year:
            return f"{authors}. {title}[J]. {year}."
        if authors:
            return f"{authors}. {title}[J]."
        if source and year:
            return f"{title}[J]. {source}, {year}."
        if source:
            return f"{title}[J]. {source}."
        if year:
            return f"{title}[J]. {year}."
        return f"{title}[J]."

    def _plain_beginner_tools(self, plan: RecommendationPlan) -> str:
        tools = self._beginner_tools(plan)
        if not tools or tools == "暂无明确推荐":
            return "表格工具和一个网络可视化工具"
        names = [name.strip() for name in tools.split("、") if name.strip()]
        if len(names) > 2:
            names = names[:2]
        return "、".join(names)

    def _plain_advanced_tools(self, plan: RecommendationPlan) -> str:
        tools = self._advanced_tools(plan)
        if not tools or tools == "暂无明确推荐":
            return "数据库或交互式可视化工具"
        names = [name.strip() for name in tools.split("、") if name.strip()]
        if len(names) > 3:
            names = names[:3]
        return "、".join(names)

    def _entity_names(self, entities: list[KnowledgeEntityRead], entity_type: str) -> str:
        names = [entity.name for entity in entities if entity.entity_type == entity_type]
        return "、".join(names[:4])

    def _route_lines(self, plans: list[RecommendationPlan]) -> list[str]:
        lines: list[str] = []
        for index, plan in enumerate(plans, start=1):
            lines.extend(
                [
                    f"### 路线 {index}：{plan.method.name}",
                    f"- 这条路线适合：{self._method_use(plan.method.name)}",
                    f"- 可以使用的技术：{self._names(plan.technologies[:4])}",
                    f"- 可以使用的工具：{self._names(plan.tools[:5])}",
                    f"- 最先要做的事：{self._first_action(plan.method.name)}",
                    "",
                ]
            )
        return lines

    def _method_use(self, method_name: str) -> str:
        uses = {
            "知识图谱": "把人物、地点、事件、作品等对象连接起来，形成可以解释的关系网络。",
            "社会网络分析": "观察人物或机构之间谁更关键、哪些群体更紧密。",
            "数据可视化": "把表格和关系结果转成图，让读者更容易理解。",
            "文本挖掘": "从大量文本里找关键词、主题、人物和模式。",
            "命名实体识别": "自动或半自动找出文本中的人物、地点、机构等名称。",
            "空间分析": "把资料放到地图上，看空间分布、迁徙或路线。",
        }
        return uses.get(method_name, "把材料转成可以分析、比较和展示的数据。")

    def _first_action(self, method_name: str) -> str:
        actions = {
            "知识图谱": "先列出实体表和关系表，不要急着画图。",
            "社会网络分析": "先确定网络里的节点是什么、边代表什么。",
            "数据可视化": "先确认你想让读者看懂哪一个发现。",
            "文本挖掘": "先整理文本并清理无关字符。",
            "命名实体识别": "先准备一小批样本文本，人工检查识别结果。",
            "空间分析": "先把地名和坐标整理出来。",
        }
        return actions.get(method_name, "先整理一张结构清楚的数据表。")

    def _beginner_tool_sort_key(self, tool) -> tuple:
        curve_order = {"low": 0, "medium": 1, "high": 2}
        return (
            0 if tool.metadata.get("open_source") is True else 1,
            0 if tool.metadata.get("programming_required") is False else 1,
            curve_order.get(tool.metadata.get("learning_curve"), 3),
            -tool.frequency,
            tool.name,
        )

    def _advanced_tool_sort_key(self, tool) -> tuple:
        curve_order = {"medium": 0, "high": 1, "low": 2}
        return (
            0 if tool.metadata.get("open_source") is True else 1,
            0 if tool.metadata.get("programming_required") is True else 1,
            curve_order.get(tool.metadata.get("learning_curve"), 3),
            -tool.frequency,
            tool.name,
        )

    def _beginner_tools(self, plan: RecommendationPlan) -> str:
        candidates = [
            tool
            for tool in plan.tools
            if tool.metadata.get("programming_required") is False
            or tool.metadata.get("learning_curve") == "low"
        ]
        candidates.sort(key=self._beginner_tool_sort_key)
        tools = [tool.name for tool in candidates]
        return "、".join(tools[:3]) if tools else self._names(plan.tools[:3])

    def _advanced_tools(self, plan: RecommendationPlan) -> str:
        candidates = [
            tool
            for tool in plan.tools
            if tool.metadata.get("programming_required") is True
            or tool.metadata.get("learning_curve") in {"medium", "high"}
        ]
        candidates.sort(key=self._advanced_tool_sort_key)
        tools = [tool.name for tool in candidates]
        return "、".join(tools[:4]) if tools else self._names(plan.tools[:4])


solution_agent_service = SolutionAgentService()

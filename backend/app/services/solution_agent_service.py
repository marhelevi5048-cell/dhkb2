from __future__ import annotations

from dataclasses import dataclass

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.knowledge import (
    EvidenceCard,
    GraphReasoningStep,
    KnowledgeEntityRead,
    QualityCheckItem,
    RecommendationEvidence,
    RecommendationPlan,
    RouteEvidenceLink,
    RouteOptionPlan,
    SolutionAgentStep,
    SolutionReportRequest,
    SolutionReportResponse,
    StructuredTechnologyRoute,
)
from app.services.knowledge_ontology import ENTITY_TYPE_LABELS
from app.services.llm_client_service import llm_client_service
from app.services.llm_solution_service import llm_solution_service
from app.services.online_case_service import online_case_service
from app.services.rag_retrieval_service import rag_retrieval_service
from app.services.recommendation_service import recommendation_service


@dataclass
class SolutionGenerationContext:
    title: str
    summary: str
    parsed_entities: list[KnowledgeEntityRead]
    plans: list[RecommendationPlan]
    evidence_documents: list[RecommendationEvidence]
    evidence_cards: list[EvidenceCard]
    online_cases: list
    graph_reasoning: list[GraphReasoningStep]
    structured_route: StructuredTechnologyRoute
    local_markdown: str
    graph_evidence_count: int
    rag_evidence_count: int


class SolutionAgentService:
    """Local agent that turns graph recommendations into a complete solution report.

    The agent pipeline is:
    requirement parsing -> graph recommendation -> RAG evidence organization ->
    optional external LLM synthesis -> local-template fallback.
    """

    async def generate(
        self,
        db: AsyncSession,
        request: SolutionReportRequest,
    ) -> SolutionReportResponse:
        context = await self.build_context(db, request)
        markdown = context.local_markdown
        llm_used = False
        llm_error = ""
        if llm_client_service.current_config():
            try:
                llm_markdown = await llm_solution_service.generate_markdown(
                    title=context.title,
                    request=request,
                    parsed_entities=context.parsed_entities,
                    plans=context.plans,
                    evidence_documents=context.evidence_documents,
                    evidence_cards=context.evidence_cards,
                    online_cases=context.online_cases,
                    graph_reasoning=context.graph_reasoning,
                    structured_route=context.structured_route,
                )
                if llm_markdown:
                    markdown = llm_markdown
                    llm_used = True
            except Exception as exc:
                llm_error = str(exc)
                logger.warning(f"外接模型生成失败，已回退到本地模板：{exc}")

        return self.response_from_context(
            context,
            markdown=markdown,
            llm_used=llm_used,
            llm_error=llm_error,
        )

    async def build_context(
        self,
        db: AsyncSession,
        request: SolutionReportRequest,
    ) -> SolutionGenerationContext:
        recommendation = await recommendation_service.recommend(db, request)
        plans = recommendation.plans[: request.max_plans]
        graph_evidence_documents = self._collect_evidence(plans)
        rag_evidence_documents = await rag_retrieval_service.retrieve(
            db,
            request=request,
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
        )
        evidence_documents = self._merge_evidence(graph_evidence_documents, rag_evidence_documents)
        online_cases = online_case_service.recommend_cases(
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
        )
        title = self._title(request)
        summary = self._summary(request, plans)
        graph_reasoning = self._graph_reasoning(
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            online_cases=online_cases,
        )
        evidence_cards = self._evidence_cards(
            request=request,
            plans=plans,
            evidence_documents=evidence_documents,
            online_cases=online_cases,
        )
        local_markdown = self._markdown(
            title=title,
            request=request,
            plans=plans,
            parsed_entities=recommendation.parsed_entities,
            evidence_documents=evidence_documents,
            evidence_cards=evidence_cards,
            online_cases=online_cases,
        )
        structured_route = self._structured_route(
            request=request,
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            online_cases=online_cases,
        )
        return SolutionGenerationContext(
            title=title,
            summary=summary,
            parsed_entities=recommendation.parsed_entities,
            plans=plans,
            evidence_documents=evidence_documents,
            evidence_cards=evidence_cards,
            online_cases=online_cases,
            graph_reasoning=graph_reasoning,
            structured_route=structured_route,
            local_markdown=local_markdown,
            graph_evidence_count=len(graph_evidence_documents),
            rag_evidence_count=len(rag_evidence_documents),
        )

    def response_from_context(
        self,
        context: SolutionGenerationContext,
        *,
        markdown: str | None = None,
        llm_used: bool = False,
        llm_error: str = "",
        llm_pending: bool = False,
    ) -> SolutionReportResponse:
        final_markdown = markdown if markdown is not None else context.local_markdown
        return SolutionReportResponse(
            title=context.title,
            summary=context.summary,
            markdown=final_markdown,
            parsed_entities=context.parsed_entities,
            plans=context.plans,
            evidence_documents=context.evidence_documents,
            evidence_cards=context.evidence_cards,
            online_cases=context.online_cases,
            graph_reasoning=context.graph_reasoning,
            structured_route=context.structured_route,
            quality_checks=self._quality_checks(
                context=context,
                markdown=final_markdown,
                llm_pending=llm_pending,
            ),
            agent_steps=[
                SolutionAgentStep(
                    name="需求解析",
                    detail=f"识别出 {len(context.parsed_entities)} 个问题、对象、方法或工具实体。",
                ),
                SolutionAgentStep(
                    name="图谱检索",
                    detail=f"从知识图谱中筛选 {len(context.plans)} 条方法-技术-工具路径。",
                ),
                SolutionAgentStep(
                    name="证据整理",
                    detail=(
                        f"汇总 {context.graph_evidence_count} 篇图谱关系文献、"
                        f"{context.rag_evidence_count} 篇混合 RAG 原文证据，压缩为 "
                        f"{len(context.evidence_cards)} 张证据卡片，并补充 {len(context.online_cases)} 个线上案例。"
                    ),
                ),
                SolutionAgentStep(
                    name="方案生成",
                    detail=(
                        "正在使用外接模型综合图谱路径、RAG 文献片段和案例资料生成文本。"
                        if llm_pending
                        else "已使用外接模型综合图谱路径、RAG 文献片段和案例资料生成文本。"
                        if llm_used
                        else (
                            f"外接模型调用失败，已回退到本地模板：{llm_error}"
                            if llm_error
                            else "未配置外接模型，已使用本地模板组织推荐文本。"
                        )
                    ),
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
        evidence_cards: list[EvidenceCard],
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
        evidence_support_text = self._evidence_support_paragraph(evidence_documents, evidence_cards)
        beginner_tools = self._plain_beginner_tools(best)
        advanced_tools = self._plain_advanced_tools(best)
        toolchain_text = self._toolchain_paragraph(best)
        option_plan_text = self._option_plan_paragraph(
            self._route_option_plans(
                request=request,
                chains=best.toolchain[:4],
                plans=plans,
                evidence_documents=evidence_documents,
                max_options=request.max_plans,
            )
        )
        method_explain = self._method_use(best.method.name)
        data_objects = (
            self._entity_names_any(parsed_entities, {"data_object", "data_source"})
            or "相关文献、人物、地点、事件、文本或档案材料"
        )
        problems = self._entity_names(parsed_entities, "problem") or "研究对象整理、关系发现和可视化表达"
        material_guidance = self._material_guidance(request, data_objects)
        relation_guidance = self._relation_guidance(request)
        data_model_guidance = self._data_model_guidance(request)
        analysis_guidance = self._analysis_guidance(request)
        focus_guidance = self._research_focus_guidance(request)

        lines: list[str] = [
            f"# {title}",
            "",
            "## 一句话建议",
            self._one_sentence(request, best),
            "",
            "## 研究对象与材料范围",
            (
                f"本方案面向“{request.question.strip()}”这一任务。系统判断它主要涉及{problems}，"
                f"适合以“{best.method.name}”作为核心方法。{material_guidance}"
            ),
            "",
            "## 重点抽取内容与关系类型",
            relation_guidance,
            "",
            "## 数据结构设计",
            data_model_guidance,
            "",
            "## 推荐技术路线",
            (
                f"建议采用“材料整理 -> 实体抽取 -> 关系确认 -> 图谱建模 -> 可视化解释”的路线。"
                f"其中“{best.method.name}”的作用是：{method_explain}"
                f"关系不要只凭共同出现就直接下结论，最好给每条关系保留证据，例如来自哪篇文献、哪段材料、哪一次共同出现。"
            ),
            "",
            "## 技术组合与工具选择",
            option_plan_text or toolchain_text,
            "",
            "## 网络分析与解释指标",
            analysis_guidance,
            "",
            "## 通用实施步骤",
            (
                "下面这组步骤适用于所有候选方案。真正执行时，只需要把第 4 步中的工具替换为你选中的方案工具链。\n"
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
            "## 证据依据",
            evidence_support_text,
            "",
            "## 参考案例",
            case_text,
            "",
            "## 风险与人工复核",
            (
                "自动抽取和可视化都只能提供辅助判断，不能替代研究者对材料的理解。"
                "如果原始材料是扫描版 PDF，需要先做文字识别，而且识别结果要检查。"
                "关系的命名也要尽量简单、稳定，例如“合作”“师生”“共同出现”“同一机构”，不要一开始就设计太复杂的分类。"
                "这样做出来的方案更容易被读者、导师或项目成员理解，也方便后续修改。"
            ),
            "",
            "## 研究问题收束建议",
            focus_guidance,
            "",
            "## 参考文献",
            evidence_text,
        ]
        return "\n\n".join(lines)

    def _structured_route(
        self,
        *,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        online_cases: list,
    ) -> StructuredTechnologyRoute:
        best = plans[0] if plans else None
        data_materials = self._structured_data_materials(parsed_entities, evidence_documents)
        methods = [plan.method.name for plan in plans[:3]]
        tools = self._unique(
            [
                tool.name
                for plan in plans[:3]
                for tool in plan.tools[:5]
            ]
        )[:8]
        tool_combinations = self._unique(
            [
                chain
                for plan in plans[:3]
                for chain in plan.toolchain[:4]
            ]
        )[:6]
        core_tasks = self._structured_core_tasks(parsed_entities, best)
        workflow_steps = self._structured_workflow_steps(best, data_materials)
        expected_outputs = self._structured_outputs(best)
        risks = self._structured_risks(parsed_entities, plans, evidence_documents)
        alternatives = self._structured_alternatives(plans, online_cases)
        option_plans = self._route_option_plans(
            request=request,
            chains=tool_combinations,
            plans=plans,
            evidence_documents=evidence_documents,
            max_options=request.max_plans,
        )

        return StructuredTechnologyRoute(
            project_goal=(
                f"围绕“{request.question.strip()}”形成一条可执行、可追溯的数字人文技术路线。"
                "系统会先确认研究对象和数据材料，再选择方法、工具和展示方式。"
            ),
            data_materials=data_materials,
            core_tasks=core_tasks,
            recommended_methods=methods or ["先补充需求描述，再由知识库匹配方法"],
            recommended_tools=tools or ["表格工具", "网络或地图可视化工具"],
            tool_combinations=tool_combinations
            or ["基础工具链：表格/CSV -> 数据清洗 -> 网络、地图或文本可视化"],
            option_plans=option_plans,
            workflow_steps=workflow_steps,
            expected_outputs=expected_outputs,
            risks=risks,
            alternatives=alternatives,
            evidence_links=self._route_evidence_links(evidence_documents, online_cases),
        )

    def _route_option_plans(
        self,
        *,
        request: SolutionReportRequest,
        chains: list[str],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        max_options: int = 3,
    ) -> list[RouteOptionPlan]:
        option_limit = max(1, min(max_options, 10))
        selected_chains = self._select_option_chains(chains, max_options=option_limit)
        if not selected_chains and plans:
            selected_chains = self._select_option_chains(
                [
                    chain
                    for plan in plans[:option_limit]
                    for chain in plan.toolchain[:3]
                ],
                max_options=option_limit,
            )
        if not selected_chains:
            selected_chains = ["基础工具链：表格/CSV -> 数据清洗 -> 网络、地图或文本可视化"]

        options: list[RouteOptionPlan] = []
        for index, chain in enumerate(selected_chains[:option_limit], start=1):
            profile = self._option_profile(chain, index)
            options.append(
                RouteOptionPlan(
                    title=f"方案{self._chinese_index(index)}：{profile['name']}",
                    summary=profile["summary"],
                    toolchain=chain,
                    suitable_for=profile["suitable_for"],
                    tradeoffs=profile["tradeoffs"],
                )
            )
        return options

    def _select_option_chains(self, chains: list[str], *, max_options: int = 3) -> list[str]:
        option_limit = max(1, min(max_options, 10))
        unique_chains = self._unique(chains)
        selected: list[str] = []
        preferences = [
            ("关系网络", "知识图谱", "网络可视化"),
            ("文本", "OCR", "语料", "词频"),
            ("空间", "地图", "GIS", "时空"),
            ("文献计量", "共现", "CiteSpace", "VOSviewer"),
            ("图数据库", "Neo4j", "长期维护", "复杂查询"),
            ("展示", "发布", "平台", "Omeka", "ECharts"),
        ]
        for keywords in preferences:
            for chain in unique_chains:
                if chain in selected:
                    continue
                if any(keyword in chain for keyword in keywords):
                    selected.append(chain)
                    break
            if len(selected) >= option_limit:
                break
        for chain in unique_chains:
            if len(selected) >= option_limit:
                break
            if chain not in selected:
                selected.append(chain)
        return selected[:option_limit]

    def _option_profile(self, chain: str, index: int) -> dict:
        if any(keyword in chain for keyword in ["图数据库", "Neo4j", "长期维护", "复杂查询"]):
            return {
                "name": "数据维护方案",
                "summary": "适合需要长期维护、复杂查询或交互展示的项目，能把一次性课程成果扩展成可持续平台。",
                "suitable_for": "数据量较大、后续还要追加材料、需要复杂关系查询或网页展示的项目。",
                "tradeoffs": ["学习成本更高", "需要更清楚的数据模型", "开发和维护时间会增加"],
            }
        if any(keyword in chain for keyword in ["关系网络", "知识图谱", "网络可视化", "Gephi", "Palladio", "Cytoscape"]):
            return {
                "name": "关系网络方案",
                "summary": "适合把人物、地点、机构、作品或事件之间的关系整理成网络，并用图谱方式解释研究发现。",
                "suitable_for": "研究重点是关系发现、节点比较、群体结构或知识图谱展示的项目。",
                "tradeoffs": ["需要先统一实体名称", "关系类型不能设计得过细", "关键关系要保留证据来源"],
            }
        if any(keyword in chain for keyword in ["文本", "OCR", "Voyant", "AntConc", "语料"]):
            return {
                "name": "文本分析方案",
                "summary": "适合从扫描件、古籍、档案或论文文本中整理语料，再做词频、主题、语境或文本可视化分析。",
                "suitable_for": "研究材料以文本为主，需要先获取、清洗并分析文本内容的项目。",
                "tradeoffs": ["OCR 结果需要人工校对", "词频不能直接等于解释", "文本清洗会影响后续分析结果"],
            }
        if any(keyword in chain for keyword in ["空间", "地图", "GIS", "QGIS", "ArcGIS"]):
            return {
                "name": "空间制图方案",
                "summary": "适合把地名、路线、区域分布或时空变化整理成地图，用空间视角展示材料结构。",
                "suitable_for": "研究问题涉及地点分布、区域比较、历史地图或时空演变的项目。",
                "tradeoffs": ["地名需要规范化", "历史地点可能存在位置不确定", "地图展示需要说明数据来源"],
            }
        if any(keyword in chain for keyword in ["展示", "发布", "ECharts", "地图", "空间", "Timeline"]):
            return {
                "name": "展示表达型",
                "summary": "适合已经有较清楚数据，希望把研究发现做成地图、时间线或交互图的项目。",
                "suitable_for": "面向课程展示、汇报页面或公众传播，需要读者快速看懂结果的项目。",
                "tradeoffs": ["对数据整理质量要求较高", "视觉表达容易掩盖证据不足", "复杂交互需要额外调试"],
            }
        if any(keyword in chain for keyword in ["文献计量", "VOSviewer", "CiteSpace"]):
            return {
                "name": "文献计量型",
                "summary": "适合从论文题录、关键词、作者机构和引用关系出发，观察一个研究主题的结构。",
                "suitable_for": "以文献综述、研究热点、机构合作或关键词共现为核心的问题。",
                "tradeoffs": ["依赖规范的题录数据", "不适合直接解释原始史料关系", "需要说明数据库来源和检索式"],
            }
        return {
            "name": "低代码验证方案" if index == 1 else "工具补充方案",
            "summary": "适合先把研究对象和关系整理出来，用少量工具快速做出可检查、可修改的成果。",
            "suitable_for": "课程项目、首次实践、时间较紧或希望少写代码的项目。",
            "tradeoffs": ["适合验证思路，但复杂查询能力有限", "展示效果相对朴素", "数据规模变大后需要升级工具"],
        }

    def _option_plan_paragraph(self, options: list[RouteOptionPlan]) -> str:
        if not options:
            return ""
        lines = [
            "下面把工具选择整理成几个候选方案。每个方案都说明工具链、适用场景和需要注意的取舍，便于根据项目难度和时间安排选择。",
        ]
        for option in options:
            lines.extend(
                [
                    f"{option.title}：{option.summary}",
                    f"工具链：{option.toolchain}",
                    f"适合情况：{option.suitable_for}",
                    f"需要注意：{'；'.join(option.tradeoffs)}",
                ]
            )
        return "\n".join(lines)

    def _structured_data_materials(
        self,
        parsed_entities: list[KnowledgeEntityRead],
        evidence_documents: list[RecommendationEvidence],
    ) -> list[str]:
        names = [
            entity.name
            for entity in parsed_entities
            if entity.entity_type in {"data_object", "data_source", "work", "place", "person", "organization", "event"}
        ]
        materials = self._unique(names)[:6]
        if evidence_documents:
            materials.append(f"本地已解析文献证据 {len(evidence_documents)} 篇")
        if not materials:
            materials.append("待整理的文本、图像、档案、地图、人物或地点资料")
        return materials

    def _structured_core_tasks(
        self,
        parsed_entities: list[KnowledgeEntityRead],
        best: RecommendationPlan | None,
    ) -> list[str]:
        task_names = [
            entity.name
            for entity in parsed_entities
            if entity.entity_type in {"problem", "task", "process_step", "outcome"}
        ]
        tasks = self._unique(task_names)[:5]
        if best:
            tasks.append(f"采用“{best.method.name}”组织分析过程")
            if best.technologies:
                tasks.append(f"把方法落到 {'、'.join(item.name for item in best.technologies[:3])} 等技术环节")
        if not tasks:
            tasks = ["材料整理", "实体与关系确认", "图谱或可视化表达", "证据回溯与解释"]
        return self._unique(tasks)[:7]

    def _structured_workflow_steps(
        self,
        best: RecommendationPlan | None,
        data_materials: list[str],
    ) -> list[str]:
        method_name = best.method.name if best else "合适的方法"
        beginner_tools = self._plain_beginner_tools(best) if best else "表格工具和可视化工具"
        return [
            f"界定材料范围：先确认要处理的资料是{data_materials[0]}，并记录来源、格式和可访问性。",
            "整理基础数据：把人物、地点、机构、作品、事件或概念整理成结构化表格。",
            f"选择核心方法：用“{method_name}”说明为什么这些材料可以被这样分析。",
            "建立实体和关系：为每个实体统一名称，为每条关系保留文献或原始材料证据。",
            f"生成初步结果：使用{beginner_tools}完成网络图、地图、时间线或专题表格。",
            "回到证据解释：检查图中关键节点和关系是否能被原文、文献或案例支持。",
        ]

    def _structured_outputs(self, best: RecommendationPlan | None) -> list[str]:
        outputs = ["清洗后的数据表", "实体表与关系表", "带证据来源的技术路线说明"]
        if best and best.tools:
            outputs.append("可展示的可视化结果或交互原型")
        else:
            outputs.append("待选择工具后的可视化或数据库原型")
        outputs.append("风险说明、替代方案和参考文献列表")
        return outputs

    def _structured_risks(
        self,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
    ) -> list[str]:
        risks: list[str] = []
        if not parsed_entities:
            risks.append("需求中没有命中明确实体，推荐结果可能偏通用，需要补充研究对象、数据类型和成果形式。")
        if not plans:
            risks.append("知识图谱没有形成稳定路径，当前方案只能作为准备材料的建议。")
            return risks

        best = plans[0]
        if not best.tools:
            risks.append("当前路径缺少明确工具，需要继续补充工具库或人工指定工具。")
        if not any(doc.evidence_texts for doc in evidence_documents):
            risks.append("部分依据只有文献题名或图谱关系，原文片段证据还不够充分。")
        if len(best.tools) > 5:
            risks.append("候选工具较多，实际项目中应先选 1-2 个主工具，避免路线过重。")
        if not risks:
            risks.append("自动推荐仍需人工审核，尤其要检查工具是否可访问、数据是否合规、关系解释是否成立。")
        return risks

    def _structured_alternatives(self, plans: list[RecommendationPlan], online_cases: list) -> list[str]:
        alternatives: list[str] = []
        for plan in plans[1:3]:
            alternatives.append(
                f"如果“{plans[0].method.name}”不适合，也可以考虑“{plan.method.name}”：{self._method_use(plan.method.name)}"
            )
        for case in online_cases[:2]:
            alternatives.append(f"展示形态可参考 {case.title}，但应根据自己的数据规模简化实现。")
        if not alternatives:
            alternatives.append("如果数据量较小，可以先采用表格整理和静态图展示；数据稳定后再扩展为数据库或交互平台。")
        return alternatives

    def _route_evidence_links(
        self,
        evidence_documents: list[RecommendationEvidence],
        online_cases: list,
    ) -> list[RouteEvidenceLink]:
        links: list[RouteEvidenceLink] = []
        for index, doc in enumerate(evidence_documents[:5], start=1):
            links.append(
                RouteEvidenceLink(
                    label=f"文献 [{index}]",
                    source_type="local_literature",
                    title=doc.title,
                    reference_index=index,
                    evidence_text=doc.evidence_texts[0] if doc.evidence_texts else None,
                )
            )
        for case in online_cases[:3]:
            links.append(
                RouteEvidenceLink(
                    label="线上案例",
                    source_type="online_case",
                    title=case.title,
                    url=case.url,
                    evidence_text=case.description,
                )
            )
        return links

    def _quality_checks(
        self,
        *,
        context: SolutionGenerationContext,
        markdown: str,
        llm_pending: bool,
    ) -> list[QualityCheckItem]:
        if llm_pending and not markdown.strip():
            return [
                QualityCheckItem(
                    name="生成状态",
                    status="running",
                    detail="正在生成正文，完整可信度检查会在生成结束后更新。",
                )
            ]

        checks = [
            self._check_requirement_match(context),
            self._check_route_completeness(context),
            self._check_evidence_grounding(context),
            self._check_tool_feasibility(context),
            self._check_readability(markdown),
            self._check_sustainability(context),
        ]
        return checks

    def _check_requirement_match(self, context: SolutionGenerationContext) -> QualityCheckItem:
        if context.parsed_entities:
            names = "、".join(entity.name for entity in context.parsed_entities[:5])
            return QualityCheckItem(
                name="需求相关性",
                status="pass",
                detail=f"已从问题中识别出 {len(context.parsed_entities)} 个实体，包括 {names}。",
            )
        return QualityCheckItem(
            name="需求相关性",
            status="warn",
            detail="未命中明确实体，系统已改用图谱高频路径生成方案；建议补充研究对象、数据类型或成果形式。",
        )

    def _check_route_completeness(self, context: SolutionGenerationContext) -> QualityCheckItem:
        route = context.structured_route
        missing = []
        if not route.recommended_methods:
            missing.append("方法")
        if not route.recommended_tools:
            missing.append("工具")
        if len(route.workflow_steps) < 5:
            missing.append("步骤")
        if not route.expected_outputs:
            missing.append("成果")
        if missing:
            return QualityCheckItem(
                name="路线完整性",
                status="warn",
                detail=f"结构化路线仍缺少 {'、'.join(missing)}，生成结果需要人工补充。",
            )
        return QualityCheckItem(
            name="路线完整性",
            status="pass",
            detail="已覆盖目标、数据、任务、方法、工具、步骤、成果、风险和替代方案。",
        )

    def _check_evidence_grounding(self, context: SolutionGenerationContext) -> QualityCheckItem:
        docs_with_snippet = sum(1 for doc in context.evidence_documents if doc.evidence_texts)
        if docs_with_snippet >= 2:
            return QualityCheckItem(
                name="证据支撑",
                status="pass",
                detail=f"已找到 {len(context.evidence_documents)} 篇本地文献，其中 {docs_with_snippet} 篇带原文片段，并补充 {len(context.online_cases)} 个案例。",
            )
        if context.evidence_documents or context.online_cases:
            return QualityCheckItem(
                name="证据支撑",
                status="warn",
                detail=f"已有 {len(context.evidence_documents)} 篇本地文献和 {len(context.online_cases)} 个案例，但原文片段证据偏少。",
            )
        return QualityCheckItem(
            name="证据支撑",
            status="fail",
            detail="没有找到可用文献或案例证据，当前方案不适合直接作为论文实验结果。",
        )

    def _check_tool_feasibility(self, context: SolutionGenerationContext) -> QualityCheckItem:
        tools = context.structured_route.recommended_tools
        if not tools:
            return QualityCheckItem(
                name="工具可执行性",
                status="fail",
                detail="没有明确工具，无法判断学生是否能按方案操作。",
            )
        if any(name in {"表格工具", "网络或地图可视化工具"} for name in tools):
            return QualityCheckItem(
                name="工具可执行性",
                status="warn",
                detail="工具推荐包含通用占位项，需要继续从工具库中确认具体工具。",
            )
        return QualityCheckItem(
            name="工具可执行性",
            status="pass",
            detail=f"已推荐 {len(tools)} 个具体工具，前端会按任务显示关系建模、文本分析、空间制图或数据维护等工具链。",
        )

    def _check_readability(self, markdown: str) -> QualityCheckItem:
        plain = markdown.strip()
        if not plain:
            return QualityCheckItem(
                name="可读性",
                status="running",
                detail="正文还在生成中，暂时不能判断可读性。",
            )
        section_count = plain.count("## ")
        if section_count >= 7 and 600 <= len(plain) <= 4500:
            return QualityCheckItem(
                name="可读性",
                status="pass",
                detail="正文已按多个小节组织，长度适合课程方案和论文样例展示。",
            )
        return QualityCheckItem(
            name="可读性",
            status="warn",
            detail="正文结构或长度不够理想，建议保留材料范围、关系类型、数据结构、技术路线、工具选择、证据依据和风险说明等小节。",
        )

    def _check_sustainability(self, context: SolutionGenerationContext) -> QualityCheckItem:
        if context.rag_evidence_count or context.graph_evidence_count:
            return QualityCheckItem(
                name="生成成本",
                status="pass",
                detail="系统先用图谱和本地 RAG 缩小候选证据，再交给模型或本地模板组织文本，避免把全部文献塞给大模型。",
            )
        return QualityCheckItem(
            name="生成成本",
            status="warn",
            detail="本次没有检索到有效证据，模型生成会更依赖通用知识，后续应提升知识库命中率。",
        )

    def _collect_evidence(self, plans: list[RecommendationPlan]) -> list[RecommendationEvidence]:
        by_id: dict[str, RecommendationEvidence] = {}
        for plan in plans:
            for doc in plan.evidence_documents:
                by_id[str(doc.document_id)] = doc
        return list(by_id.values())

    def _merge_evidence(
        self,
        graph_docs: list[RecommendationEvidence],
        rag_docs: list[RecommendationEvidence],
    ) -> list[RecommendationEvidence]:
        by_id: dict[str, RecommendationEvidence] = {}
        rag_order = {str(doc.document_id): index for index, doc in enumerate(rag_docs)}
        for doc in [*graph_docs, *rag_docs]:
            key = str(doc.document_id)
            existing = by_id.get(key)
            if not existing:
                by_id[key] = doc.model_copy(deep=True)
                continue

            snippets = [*existing.evidence_texts]
            for snippet in doc.evidence_texts:
                if snippet and snippet not in snippets:
                    snippets.append(snippet)
            existing.evidence_texts = snippets[:4]
            if existing.relation != doc.relation:
                existing.relation = "graph_and_rag_evidence"

        relation_priority = {
            "graph_and_rag_evidence": 0,
            "hybrid_rag_retrieval": 1,
            "rag_chunk_retrieval": 2,
            "direct_or_path_evidence": 3,
        }
        return sorted(
            by_id.values(),
            key=lambda doc: (
                0 if str(doc.document_id) in rag_order else 1,
                rag_order.get(str(doc.document_id), 999),
                relation_priority.get(doc.relation or "", 3),
                -len(doc.evidence_texts),
                doc.title,
            ),
        )

    def _evidence_cards(
        self,
        *,
        request: SolutionReportRequest,
        plans: list[RecommendationPlan],
        evidence_documents: list[RecommendationEvidence],
        online_cases: list,
        max_cards: int = 4,
    ) -> list[EvidenceCard]:
        cards: list[EvidenceCard] = []
        used_roles: set[str] = set()
        question_text = self._question_text(request)
        plan_text = " ".join(
            [
                plan.method.name
                + " "
                + " ".join(item.name for item in plan.technologies[:4])
                + " "
                + " ".join(item.name for item in plan.tools[:4])
                for plan in plans[:3]
            ]
        )
        for index, doc in enumerate(evidence_documents[:8], start=1):
            snippet = doc.evidence_texts[0] if doc.evidence_texts else ""
            role, label = self._evidence_role(f"{question_text} {plan_text} {doc.title} {snippet}")
            if role in used_roles and len(cards) >= 2:
                continue
            summary = self._evidence_summary(role, doc.title, snippet)
            if not summary:
                continue
            used_roles.add(role)
            cards.append(
                EvidenceCard(
                    role=role,
                    role_label=label,
                    summary=summary,
                    source_type="local_literature",
                    source_title=doc.title,
                    source_label=f"文献[{index}]",
                    document_id=doc.document_id,
                    reference_index=index,
                    evidence_text=snippet or None,
                    confidence=self._evidence_card_confidence(doc, snippet),
                )
            )
            if len(cards) >= max_cards:
                return cards

        for case in online_cases[: max_cards - len(cards)]:
            summary = self._shorten_text(case.description or "该案例可作为相关数字人文实践参照。", 72)
            cards.append(
                EvidenceCard(
                    role="case",
                    role_label="案例参照",
                    summary=summary,
                    source_type="online_case",
                    source_title=case.title,
                    source_label="线上案例",
                    url=case.url,
                    confidence=65,
                )
            )
            if len(cards) >= max_cards:
                break
        return cards

    def _evidence_role(self, text: str) -> tuple[str, str]:
        if any(keyword in text for keyword in ["风险", "问题", "不足", "误差", "校对", "人工", "准确率", "局限"]):
            return "risk", "风险提醒"
        if any(keyword in text for keyword in ["Gephi", "D3", "D3.js", "Neo4j", "QGIS", "ArcGIS", "OpenRefine", "VOSviewer", "CiteSpace", "工具", "平台"]):
            return "tool", "工具依据"
        if any(keyword in text for keyword in ["知识图谱", "社会网络", "网络分析", "文本分析", "空间分析", "文献计量", "方法", "模型"]):
            return "method", "方法依据"
        if any(keyword in text for keyword in ["地方志", "古籍", "地图", "藏品", "文献", "数据", "实体", "关系", "元数据", "语料"]):
            return "data", "数据依据"
        return "evidence", "文献依据"

    def _evidence_summary(self, role: str, title: str, snippet: str) -> str:
        cleaned = self._shorten_text(snippet, 72) if snippet else ""
        if cleaned:
            prefix = {
                "method": "支持方法选择：",
                "tool": "支持工具选择：",
                "data": "支持数据建模：",
                "risk": "提醒复核风险：",
                "evidence": "提供文献依据：",
            }.get(role, "提供依据：")
            return f"{prefix}{cleaned}"
        if title:
            return f"该文献与当前推荐路径相关，可作为“{title}”方向的补充依据。"
        return ""

    def _evidence_card_confidence(self, doc: RecommendationEvidence, snippet: str) -> int:
        score = 58
        if snippet:
            score += 18
        if doc.relation == "graph_and_rag_evidence":
            score += 14
        elif doc.relation == "hybrid_rag_retrieval":
            score += 10
        elif doc.relation == "direct_or_path_evidence":
            score += 6
        if doc.authors:
            score += 3
        if doc.source:
            score += 3
        return min(score, 95)

    def _shorten_text(self, value: str, limit: int = 90) -> str:
        text = " ".join(str(value or "").replace("...", "").replace("…", "").split())
        text = text.strip(" ，,。.;；")
        if len(text) <= limit:
            return text
        return f"{text[: limit - 3]}..."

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
                title="4. 用本地文献、RAG 片段和线上案例校验",
                detail="如果同一路线能在图谱关系、原文片段和成熟数字人文案例中同时找到依据，它会比孤立出现的工具更可信。",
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
        return ENTITY_TYPE_LABELS.get(entity_type, entity_type)

    def _entity_text(self, entities: list[KnowledgeEntityRead]) -> str:
        if not entities:
            return "未命中明确实体，将按知识图谱高频路径推荐"
        return "、".join(
            f"{ENTITY_TYPE_LABELS.get(entity.entity_type, entity.entity_type)}：{entity.name}"
            for entity in entities
        )

    def _names(self, items: list) -> str:
        return "、".join(item.name for item in items) if items else "暂无明确推荐"

    def _list_text(self, items: list[str]) -> str:
        return "；".join(items) if items else "暂无"

    def _unique(self, values: list[str]) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for value in values:
            text = str(value or "").strip()
            if text and text not in seen:
                seen.add(text)
                result.append(text)
        return result

    def _chinese_index(self, index: int) -> str:
        labels = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]
        if 1 <= index <= len(labels):
            return labels[index - 1]
        return str(index)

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

    def _question_text(self, request: SolutionReportRequest) -> str:
        return f"{request.question or ''}\n{request.constraints or ''}".lower()

    def _material_guidance(self, request: SolutionReportRequest, data_objects: str) -> str:
        text = self._question_text(request)
        if any(keyword in text for keyword in ["地方志", "方志", "县志", "府志", "人物关系"]):
            return (
                "材料范围建议先限定在一个地区和一组志书版本，不要一开始铺得太大。"
                "优先阅读人物志、列传、选举志、职官表、艺文志和杂记：人物志提供生平与亲属线索，"
                "选举志和职官表适合抽取同科、同僚、前后任关系，艺文志和序跋材料适合抽取交游、唱和和文人圈层关系。"
            )
        if any(keyword in text for keyword in ["古籍", "ocr", "文本", "语料", "关键词"]):
            return (
                "材料范围建议先按版本、卷册和页码建立清单。扫描件要先做 OCR 和人工校对，"
                "再把正文、页码、章节标题、关键词和实体出现位置整理成可追溯文本数据。"
            )
        if any(keyword in text for keyword in ["地图", "gis", "地名", "空间", "时空"]):
            return (
                "材料范围建议先整理地图版本、地名表、时间范围和坐标依据。"
                "历史地名可能存在异名、迁移和位置不确定，要保留原始地名、现代地名、坐标来源和置信说明。"
            )
        if any(keyword in text for keyword in ["博物馆", "藏品", "展品", "非遗", "影像"]):
            return (
                "材料范围建议从藏品或资源目录开始，先统一名称、年代、地点、人物、机构、媒介类型和版权状态。"
                "每条资源都要保留来源链接、馆藏编号或采集记录，方便后续展示和复核。"
            )
        if any(keyword in text for keyword in ["文献计量", "关键词共现", "机构合作", "研究热点"]):
            return (
                "材料范围建议先固定数据库、检索式、时间段和文献类型。"
                "题录数据要包括题名、作者、机构、关键词、摘要、年份、来源和引用信息，否则后续共现分析会不稳定。"
            )
        return (
            f"材料范围应先围绕{data_objects}建立清单，记录来源、格式、时间范围、采集方式和可访问性。"
            "不要急着进入工具操作，先确认材料是否足够支撑研究问题。"
        )

    def _relation_guidance(self, request: SolutionReportRequest) -> str:
        text = self._question_text(request)
        if any(keyword in text for keyword in ["地方志", "方志", "县志", "府志", "人物关系", "历史人物"]):
            return "\n".join(
                [
                    "可以把抽取对象分成三层：人物实体、辅助实体和关系证据。人物实体包括姓名、字号、籍贯、生卒年、身份标签；辅助实体包括地点、官职、机构、作品、事件和志书章节；关系证据则记录原文出处。",
                    "",
                    "| 关系类型 | 适合抽取的内容 | 常见材料来源 |",
                    "| --- | --- | --- |",
                    "| 血缘/宗族 | 父子、兄弟、同族、族谱线索 | 人物志、家传、墓志材料 |",
                    "| 姻亲 | 翁婿、配偶家族、姻亲网络 | 人物传记、家族记载 |",
                    "| 师承 | 受业、门人、从游、讲学关系 | 人物志、艺文志、书院材料 |",
                    "| 交游 | 友善、唱和、结社、同游 | 艺文志、序跋、杂记 |",
                    "| 仕宦 | 同僚、上下级、前后任、同科 | 职官表、选举志 |",
                    "| 地缘 | 同乡、同县、同书院、同活动地点 | 地理志、人物志、书院志 |",
                    "",
                    "抽取时要把“明确关系”和“弱共现”分开。明确关系可以直接入边表，弱共现只能作为候选关系，必须保留原文片段等待人工确认。",
                ]
            )
        if any(keyword in text for keyword in ["古籍", "ocr", "文本", "语料"]):
            return (
                "重点抽取文本层面的实体和模式：人物、地名、机构、时间、作品名、关键词、主题词和章节结构。"
                "如果要做关系图，可以从共同出现、同一段落、同一事件、引用和叙事顺序中生成候选关系，但要避免把简单共现直接解释成真实关系。"
            )
        if any(keyword in text for keyword in ["地图", "gis", "地名", "空间", "时空"]):
            return (
                "重点抽取地点实体、地名别称、时间点、行政层级、坐标、路线和空间事件。"
                "关系类型可以包括位于、邻近、经过、迁移、管辖和同属区域。每个坐标都要记录来源和不确定性。"
            )
        if any(keyword in text for keyword in ["文献计量", "关键词共现", "机构合作"]):
            return (
                "重点抽取作者、机构、关键词、主题、年份、来源期刊和引用关系。"
                "关系类型可以包括作者合作、机构合作、关键词共现、文献引用和主题相似。检索式和数据库来源必须写清楚。"
            )
        return (
            "重点抽取实体、关系和证据三类信息。实体说明研究对象是什么，关系说明对象之间如何连接，证据说明这个连接来自哪里。"
            "关系类型宜先保持少而稳定，例如包含、使用、关联、共同出现、发生于、产生结果等，后续再细分。"
        )

    def _data_model_guidance(self, request: SolutionReportRequest) -> str:
        text = self._question_text(request)
        if any(keyword in text for keyword in ["地方志", "人物关系", "历史人物", "知识图谱", "网络图"]):
            return (
                "建议至少建立两张核心表。节点表记录 ID、姓名、别名、籍贯、生卒年、身份标签、来源文献和备注；"
                "边表记录 source_id、target_id、关系类型、关系方向、证据原文、志书名称、卷次页码、置信度和审核状态。"
                "如果后续要做知识图谱，可以再增加地点表、官职表、作品表和事件表；如果只是课程展示，节点表和边表已经足够。"
            )
        if any(keyword in text for keyword in ["文献计量", "关键词共现", "机构合作"]):
            return (
                "建议建立文献表、作者表、机构表、关键词表和关系表。文献表保存题名、摘要、年份、来源和 DOI；"
                "关系表保存作者-文献、机构-作者、关键词-文献、关键词共现和文献引用关系。"
            )
        return (
            "建议先用实体表和关系表承载数据。实体表记录 ID、名称、类型、描述、来源和备注；"
            "关系表记录起点、终点、关系类型、证据文本、来源、置信度和审核状态。"
            "这样后续无论导入 Gephi、Neo4j、QGIS 还是可视化前端，都能复用同一套数据。"
        )

    def _analysis_guidance(self, request: SolutionReportRequest) -> str:
        text = self._question_text(request)
        if any(keyword in text for keyword in ["人物关系", "网络图", "社会网络", "知识图谱", "地方志"]):
            return (
                "网络图生成后，不要只看图是否漂亮，还要解释结构。可以用度中心性识别连接最多的人物，"
                "用中介中心性观察连接不同群体的桥梁人物，用社群发现识别宗族、书院、官僚或文人圈层。"
                "节点颜色可以表示社群或身份，节点大小可以表示中心性，边颜色可以表示关系类型。"
                "所有关键发现都要回到原文证据中复核，避免把布局结果误读成历史事实。"
            )
        if any(keyword in text for keyword in ["地图", "gis", "空间", "时空"]):
            return (
                "空间分析重点看分布、聚集、路径和时间变化。可以比较不同时间段的地点分布，"
                "检查核心地点、迁移路线和区域集中现象，并说明坐标误差对解释的影响。"
            )
        if any(keyword in text for keyword in ["文献计量", "关键词共现", "研究热点"]):
            return (
                "文献计量分析重点看关键词共现、作者合作、机构合作和时间趋势。"
                "解释时要结合检索式和数据库范围，不要把数据库中的热点直接等同于整个领域的真实热点。"
            )
        return (
            "解释指标要围绕研究问题选择。关系型数据可以看中心性、社群和桥接节点；文本数据可以看关键词、主题和语境；"
            "空间数据可以看分布、聚集和变化。指标只是辅助，最终解释仍要回到材料和证据。"
        )

    def _research_focus_guidance(self, request: SolutionReportRequest) -> str:
        text = self._question_text(request)
        if any(keyword in text for keyword in ["地方志", "人物关系", "历史人物"]):
            return (
                "建议把题目收束到一个更具体的历史问题，例如“清代某县科举人物网络与地方权力结构”、"
                "“某地区书院师承关系与地方知识共同体”或“某县志人物传记中的同僚网络”。"
                "这样网络图才不只是连线展示，而能服务于明确的历史解释。"
            )
        if any(keyword in text for keyword in ["古籍", "ocr", "文本"]):
            return (
                "建议把题目收束为一个可验证的文本问题，例如某类概念在不同卷次中的变化、某类人物称谓的分布，"
                "或某一主题在文本中的叙述方式。"
            )
        if any(keyword in text for keyword in ["地图", "gis", "空间"]):
            return "建议把题目收束为某一时间段、某类地点或某条路线的空间变化，避免只做静态地图展示。"
        if any(keyword in text for keyword in ["文献计量", "研究热点"]):
            return "建议把题目收束为某一时间段、数据库和检索式下的研究结构分析，并明确结果只代表该数据来源。"
        return "建议把项目题目进一步收束为“对象 + 材料范围 + 方法 + 解释问题”，这样更适合课程报告和论文写作。"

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

    def _toolchain_paragraph(self, plan: RecommendationPlan) -> str:
        if plan.toolchain:
            lines = ["建议不要把工具理解为单个软件，而是按工具链组合使用："]
            lines.extend(f"{index}. {chain}" for index, chain in enumerate(plan.toolchain[:4], start=1))
            lines.append(
                "课程项目建议先选择最贴合研究任务、最容易产出可检查成果的一条工具链；如果后续数据规模变大或需要长期维护，再补充数据库、自动抽取或网页展示环节。"
            )
            return "\n".join(lines)
        return (
            f"推荐先用表格整理实体和关系，再结合 {self._plain_beginner_tools(plan)} 做初步网络图或可视化。"
            f"如果后续需要长期维护、复杂查询或交互展示，再补充数据清洗、自动抽取、图数据库或网页展示工具，例如 {self._plain_advanced_tools(plan)}。"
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

    def _evidence_support_paragraph(
        self,
        evidence_documents: list[RecommendationEvidence],
        evidence_cards: list[EvidenceCard],
    ) -> str:
        if evidence_cards:
            rows = [
                f"- {card.role_label}：{card.summary}（{card.source_label}：{card.source_title}）"
                for card in evidence_cards[:4]
            ]
            return "\n".join(
                [
                    "系统先把检索到的文献片段和案例资料压缩成少量证据卡片，正文只保留最关键依据，避免用长段原文淹没方案：",
                    *rows,
                    "完整原文片段仍保留在下方依据区，适合需要核查时再展开查看。",
                ]
            )
        rows: list[str] = []
        for index, doc in enumerate(evidence_documents[:4], start=1):
            if not doc.evidence_texts:
                continue
            rows.append(f"[{index}] 《{doc.title}》：{self._shorten_text(doc.evidence_texts[0], 110)}")
        if not rows:
            return "当前推荐可以追溯到本地文献题名和图谱关系，但还没有检索到足够清楚的原文证据片段。建议继续扩充文献解析结果，或把研究任务描述得更具体。"
        return "\n".join(
            [
                "下面这些片段来自图谱关系证据和混合 RAG 原文检索，说明推荐路线不是只来自工具名称，而是有文献语境支撑：",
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

    def _entity_names_any(self, entities: list[KnowledgeEntityRead], entity_types: set[str]) -> str:
        names = [entity.name for entity in entities if entity.entity_type in entity_types]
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
            "文本分析": "把文本材料整理成可检索、可比较、可解释的数据，适合做关键词、主题和实体分析。",
            "网络分析": "把人物、机构、地点或概念之间的关系转成网络，观察核心节点和群体结构。",
            "空间人文分析": "把地点、路线和时间放到地图或时空框架里，解释空间分布和变化。",
            "知识组织": "把分散材料整理成实体、概念、关系和证据，方便查询、解释和复用。",
            "可视化叙事": "把数据分析结果转成读者能看懂的图、地图、时间线或交互页面。",
            "文献计量分析": "用题录、关键词、作者机构或引文数据观察研究主题和学术结构。",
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

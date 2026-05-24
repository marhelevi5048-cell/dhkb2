from __future__ import annotations

import uuid
from collections import defaultdict

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.knowledge_repository import KnowledgeRepository
from app.schemas.knowledge import (
    KnowledgeEntityRead,
    RecommendationEvidence,
    RecommendationPlan,
    RecommendationRequest,
    RecommendationResponse,
    RecommendationTraceStep,
)
from app.services.knowledge_extraction_service import knowledge_extraction_service
from app.services.knowledge_ontology import (
    ENTITY_TYPE_LABELS,
    METHOD_INBOUND_RELATIONS,
    METHOD_RECOMMENDATION_TYPES,
    METHOD_TECH_RELATIONS,
    METHOD_TOOL_RELATIONS,
    RECOMMENDATION_INPUT_TYPES,
    TECH_TOOL_RELATIONS,
    TECHNOLOGY_TYPES,
    TOOL_CHAIN_TEMPLATES,
    TOOL_ROLE_BY_NAME,
    TOOL_TYPES,
)


class RecommendationService:
    async def recommend(
        self,
        db: AsyncSession,
        request: RecommendationRequest,
    ) -> RecommendationResponse:
        repo = KnowledgeRepository(db)
        graph = await repo.recommendation_graph()
        entity_rows = graph["entities"]
        relations = graph["relations"]
        frequency = graph["frequency"]
        entity_docs = graph["entity_docs"]

        entity_by_id = {row["id"]: row for row in entity_rows}
        entity_by_key = {(row["entity_type"], row["name"]): row for row in entity_rows}
        parsed_mentions, _ = knowledge_extraction_service.extract_from_chunks(
            [{"chunk_index": 0, "content": f"{request.question}\n{request.constraints or ''}"}]
        )
        parsed_keys = {
            (item["entity_type"], item["name"])
            for item in parsed_mentions
            if item["entity_type"] in RECOMMENDATION_INPUT_TYPES
        }
        parsed_entities = [
            self._entity_read(entity_by_key[key])
            for key in parsed_keys
            if key in entity_by_key
        ]

        method_rows = [row for row in entity_rows if row["entity_type"] in METHOD_RECOMMENDATION_TYPES]
        method_by_id = {row["id"]: row for row in method_rows}
        relation_index = self._index_relations(relations, entity_by_id)
        centrality = self._centrality(entity_rows, relations, frequency)

        method_scores: dict[uuid.UUID, int] = defaultdict(int)
        method_reasons: dict[uuid.UUID, list[str]] = defaultdict(list)
        method_docs: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)

        for method in method_rows:
            method_id = method["id"]
            method_scores[method_id] += int(frequency.get(method_id, 0) * 0.08)
            method_scores[method_id] += int(centrality.get(method_id, 0) * 0.15)
            if frequency.get(method_id, 0):
                method_reasons[method_id].append("该方法在文献库中有直接证据")
                method_docs[method_id].update(entity_docs.get(method_id, set()))

        for key in parsed_keys:
            entity = entity_by_key.get(key)
            if not entity:
                continue
            entity_id = entity["id"]
            entity_type = entity["entity_type"]

            if entity_type in METHOD_RECOMMENDATION_TYPES:
                method_scores[entity_id] += 90
                method_reasons[entity_id].append("需求中直接提到了该方法")
                method_docs[entity_id].update(entity_docs.get(entity_id, set()))
                continue

            if entity_type in TECHNOLOGY_TYPES:
                for method_id, relation in relation_index["tech_to_methods"].get(entity_id, {}).items():
                    method_scores[method_id] += 45 + relation.weight
                    method_reasons[method_id].append(f"匹配到技术：{entity['name']}")
                    method_docs[method_id].update(self._relation_docs(relation, entity_docs, entity_id, method_id))
                continue

            if entity_type in TOOL_TYPES:
                for method_id, relation in relation_index["tool_to_methods"].get(entity_id, {}).items():
                    method_scores[method_id] += 42 + relation.weight
                    method_reasons[method_id].append(f"匹配到工具：{entity['name']}")
                    method_docs[method_id].update(self._relation_docs(relation, entity_docs, entity_id, method_id))
                continue

            for method_id, relation in relation_index["input_to_methods"].get(entity_id, {}).items():
                method_scores[method_id] += 55 + relation.weight
                method_reasons[method_id].append(f"匹配到{self._entity_type_label(entity_type)}：{entity['name']}")
                method_docs[method_id].update(self._relation_docs(relation, entity_docs, entity_id, method_id))

        if not any(score > 0 for score in method_scores.values()):
            for method in method_rows:
                method_id = method["id"]
                method_scores[method_id] = int(frequency.get(method_id, 0) + centrality.get(method_id, 0))
                method_reasons[method_id].append("未命中明确需求实体，按图谱中心性和文献频次推荐")

        plans = await self._build_plans(
            repo=repo,
            request=request,
            request_terms=[key[1] for key in parsed_keys],
            method_scores=method_scores,
            method_reasons=method_reasons,
            method_docs=method_docs,
            method_by_id=method_by_id,
            relation_index=relation_index,
            centrality=centrality,
            entity_docs=entity_docs,
        )
        return RecommendationResponse(parsed_entities=parsed_entities, plans=plans[: request.top_k])

    def _index_relations(self, relations: list, entity_by_id: dict[uuid.UUID, dict]) -> dict:
        index = {
            "input_to_methods": defaultdict(dict),
            "method_to_technologies": defaultdict(dict),
            "method_to_tools": defaultdict(dict),
            "tech_to_tools": defaultdict(dict),
            "tech_tool_relations": defaultdict(list),
            "tech_to_methods": defaultdict(dict),
            "tool_to_methods": defaultdict(dict),
            "method_relations": defaultdict(list),
        }
        for relation in relations:
            source = entity_by_id.get(relation.source_entity_id)
            target = entity_by_id.get(relation.target_entity_id)
            if not source or not target:
                continue

            if relation.relation_type in METHOD_INBOUND_RELATIONS and target["entity_type"] in METHOD_RECOMMENDATION_TYPES:
                index["input_to_methods"][source["id"]][target["id"]] = relation
                index["method_relations"][target["id"]].append(relation)

            if (
                relation.relation_type in {"produces_outcome", "constrained_by"}
                and source["entity_type"] in METHOD_RECOMMENDATION_TYPES
                and target["entity_type"] in {"outcome", "constraint"}
            ):
                index["input_to_methods"][target["id"]][source["id"]] = relation
                index["method_relations"][source["id"]].append(relation)

            if relation.relation_type in METHOD_TECH_RELATIONS and source["entity_type"] in METHOD_RECOMMENDATION_TYPES:
                index["method_to_technologies"][source["id"]][target["id"]] = target
                index["tech_to_methods"][target["id"]][source["id"]] = relation
                index["method_relations"][source["id"]].append(relation)

            if relation.relation_type in METHOD_TOOL_RELATIONS and source["entity_type"] in METHOD_RECOMMENDATION_TYPES:
                index["method_to_tools"][source["id"]][target["id"]] = target
                index["tool_to_methods"][target["id"]][source["id"]] = relation
                index["method_relations"][source["id"]].append(relation)

            if relation.relation_type in TECH_TOOL_RELATIONS and source["entity_type"] in TECHNOLOGY_TYPES:
                index["tech_to_tools"][source["id"]][target["id"]] = target
                index["tech_tool_relations"][source["id"]].append(relation)
        return index

    def _centrality(self, entity_rows: list[dict], relations: list, frequency: dict) -> dict[uuid.UUID, float]:
        centrality: dict[uuid.UUID, float] = defaultdict(float)
        for relation in relations:
            centrality[relation.source_entity_id] += relation.weight
            centrality[relation.target_entity_id] += relation.weight
        for row in entity_rows:
            centrality[row["id"]] += int(frequency.get(row["id"], 0) * 0.5)
        return centrality

    async def _build_plans(
        self,
        repo: KnowledgeRepository,
        request: RecommendationRequest,
        request_terms: list[str],
        method_scores: dict[uuid.UUID, int],
        method_reasons: dict[uuid.UUID, list[str]],
        method_docs: dict[uuid.UUID, set[uuid.UUID]],
        method_by_id: dict[uuid.UUID, dict],
        relation_index: dict,
        centrality: dict[uuid.UUID, float],
        entity_docs: dict[uuid.UUID, set[uuid.UUID]],
    ) -> list[RecommendationPlan]:
        all_doc_ids = {doc_id for ids in method_docs.values() for doc_id in ids}
        document_map = await repo.list_documents_by_ids(all_doc_ids)
        constraints = (request.constraints or "").lower()

        plans: list[RecommendationPlan] = []
        for method_id, base_score in sorted(method_scores.items(), key=lambda item: item[1], reverse=True):
            method = method_by_id.get(method_id)
            if not method or base_score <= 0:
                continue

            technologies = list(relation_index["method_to_technologies"].get(method_id, {}).values())
            direct_tools = relation_index["method_to_tools"].get(method_id, {})
            tool_map = dict(direct_tools)
            for tech in technologies:
                tool_map.update(relation_index["tech_to_tools"].get(tech["id"], {}))
            tools = list(tool_map.values())

            completeness = self._path_completeness(technologies, tools, method_docs.get(method_id, set()))
            constraint_score, constraint_matches = self._constraint_score(tools, constraints)
            score = base_score + int(completeness * 50) + constraint_score
            reasons = self._unique(method_reasons.get(method_id, []))
            if technologies:
                reasons.append("已形成方法—技术链条")
            if tools:
                reasons.append("已形成可执行工具链")
            if completeness >= 0.99:
                reasons.append("路径完整度高，适合直接形成选型方案")

            method_doc_ids = method_docs.get(method_id, set())
            evidence_texts = self._method_evidence_texts(
                method_id=method_id,
                technologies=technologies,
                relation_index=relation_index,
                allowed_doc_ids=method_doc_ids,
            )
            evidence_docs = [
                doc
                for doc_id, doc in document_map.items()
                if doc_id in method_doc_ids
            ]
            evidence_docs.sort(
                key=lambda doc: (
                    -self._evidence_doc_score(
                        doc=doc,
                        snippets=evidence_texts.get(doc.id, []),
                        request_terms=request_terms,
                        method=method,
                        technologies=technologies,
                        tools=tools,
                    ),
                    doc.title,
                )
            )
            evidence = [
                RecommendationEvidence(
                    document_id=doc.id,
                    title=doc.title,
                    authors=[str(author) for author in (doc.authors or []) if str(author).strip()],
                    publication_year=doc.publication_year,
                    source=doc.source,
                    evidence_texts=evidence_texts.get(doc.id, []),
                    relation="direct_or_path_evidence",
                )
                for doc in evidence_docs
            ][:5]

            plans.append(
                RecommendationPlan(
                    method=self._entity_read(method),
                    technologies=[self._entity_read(item) for item in technologies[:6]],
                    tools=[self._entity_read(item) for item in tools[:8]],
                    score=score,
                    completeness=round(completeness, 2),
                    centrality=round(float(centrality.get(method_id, 0)), 2),
                    toolchain=self._toolchain(
                        method=method,
                        technologies=technologies,
                        tools=tools,
                        request_terms=request_terms,
                        constraints=constraints,
                    ),
                    path=self._path(method, technologies, tools),
                    constraint_matches=constraint_matches,
                    reasons=self._unique(reasons)[:6],
                    evidence_documents=evidence,
                    evidence_chain=self._evidence_chain(
                        request_terms=request_terms,
                        method=method,
                        technologies=technologies,
                        tools=tools,
                        reasons=self._unique(reasons)[:6],
                        evidence=evidence,
                        constraint_matches=constraint_matches,
                    ),
                )
            )
        return sorted(plans, key=lambda item: item.score, reverse=True)

    def _evidence_chain(
        self,
        *,
        request_terms: list[str],
        method: dict,
        technologies: list[dict],
        tools: list[dict],
        reasons: list[str],
        evidence: list[RecommendationEvidence],
        constraint_matches: list[str],
    ) -> list[RecommendationTraceStep]:
        matched_terms = self._unique([term for term in request_terms if term])[:8]
        path_items = self._path(method, technologies, tools)
        doc_items = [
            self._reference_line(doc)
            for doc in evidence[:5]
        ]
        return [
            RecommendationTraceStep(
                stage="需求命中",
                detail=(
                    "系统先把你的问题和限制条件切成可检索的研究对象、任务、方法或工具实体。"
                    if matched_terms
                    else "系统没有命中非常明确的需求实体，因此会优先依据图谱中的高频方法和中心路径推荐。"
                ),
                items=matched_terms or ["未命中明确词表实体"],
            ),
            RecommendationTraceStep(
                stage="图谱路径",
                detail="系统在知识图谱中寻找“方法-技术-工具”的可执行路径，而不是只按关键词罗列工具。",
                items=path_items or [f"方法:{method['name']}"],
            ),
            RecommendationTraceStep(
                stage="推荐依据",
                detail="这些理由来自实体关系、文献频次、图谱中心性和路径完整度的综合评分。",
                items=reasons or ["该方法在图谱中有一定文献支持"],
            ),
            RecommendationTraceStep(
                stage="文献证据",
                detail="优先列出与该路径直接相关的文献，片段越具体，说明图谱关系越容易追溯。",
                items=doc_items or ["暂无直接文献证据，建议补充或审核更多候选关系"],
            ),
            RecommendationTraceStep(
                stage="约束匹配",
                detail="最后再检查工具是否符合开源、少代码、学习曲线等限制条件。",
                items=constraint_matches or ["暂未识别到明确约束匹配"],
            ),
        ]

    def _path_completeness(self, technologies: list[dict], tools: list[dict], docs: set[uuid.UUID]) -> float:
        score = 0.4
        if technologies:
            score += 0.25
        if tools:
            score += 0.25
        if docs:
            score += 0.1
        return min(score, 1.0)

    def _constraint_score(self, tools: list[dict], constraints: str) -> tuple[int, list[str]]:
        score = 0
        matches: list[str] = []
        wants_open_source = "开源" in constraints or "open source" in constraints
        no_programming = "不会编程" in constraints or "不编程" in constraints or "低代码" in constraints or "少代码" in constraints
        easy = "简单" in constraints or "入门" in constraints or "学习曲线低" in constraints or "易上手" in constraints
        for tool in tools:
            metadata = tool.get("metadata", {})
            name = tool["name"]
            if wants_open_source and metadata.get("open_source") is True:
                score += 10
                matches.append(f"{name} 开源")
            if no_programming and metadata.get("programming_required") is False:
                score += 10
                matches.append(f"{name} 不要求编程")
            if easy and metadata.get("learning_curve") == "low":
                score += 8
                matches.append(f"{name} 学习曲线低")
        return score, self._unique(matches)[:8]

    def _relation_docs(
        self,
        relation,
        entity_docs: dict[uuid.UUID, set[uuid.UUID]],
        *entity_ids: uuid.UUID,
    ) -> set[uuid.UUID]:
        docs: set[uuid.UUID] = set()
        if relation.document_id:
            docs.add(relation.document_id)
        for entity_id in entity_ids:
            docs.update(entity_docs.get(entity_id, set()))
        return docs

    def _method_evidence_texts(
        self,
        method_id: uuid.UUID,
        technologies: list[dict],
        relation_index: dict,
        allowed_doc_ids: set[uuid.UUID],
    ) -> dict[uuid.UUID, list[str]]:
        snippets: dict[uuid.UUID, list[str]] = defaultdict(list)
        candidate_relations = list(relation_index["method_relations"].get(method_id, []))
        for tech in technologies:
            candidate_relations.extend(relation_index["tech_tool_relations"].get(tech["id"], []))

        for relation in candidate_relations:
            if not relation.document_id or relation.document_id not in allowed_doc_ids:
                continue
            if len(snippets[relation.document_id]) >= 3:
                continue
            text = self._clean_evidence_text(relation.evidence_text)
            if not text:
                continue
            if text in snippets[relation.document_id]:
                continue
            snippets[relation.document_id].append(text)
        return snippets

    def _clean_evidence_text(self, value: str | None) -> str:
        if not value:
            return ""
        text = " ".join(str(value).split())
        text = text.strip(" ，,。.;；")
        if len(text) > 180:
            text = f"{text[:177]}..."
        return text

    def _evidence_doc_score(
        self,
        doc,
        snippets: list[str],
        request_terms: list[str],
        method: dict,
        technologies: list[dict],
        tools: list[dict],
    ) -> int:
        text = f"{doc.title}\n{' '.join(snippets)}".lower()
        score = len(snippets) * 8

        for term in request_terms:
            if term and term.lower() in text:
                score += 12

        if method["name"].lower() in text:
            score += 10

        for item in technologies[:4]:
            if item["name"].lower() in text:
                score += 4

        for item in tools[:4]:
            if item["name"].lower() in text:
                score += 4

        if doc.authors:
            score += 2
        if doc.source:
            score += 1
        if doc.publication_year:
            score += 1

        bad_title_markers = {"jiangsu university", "untitled", "unknown"}
        if str(doc.title).strip().lower() in bad_title_markers:
            score -= 20
        return score

    def _toolchain(
        self,
        *,
        method: dict,
        technologies: list[dict],
        tools: list[dict],
        request_terms: list[str],
        constraints: str,
    ) -> list[str]:
        constraint_terms = set(constraints.replace("，", " ").replace(",", " ").split())
        user_context_terms = {
            *request_terms,
            *constraint_terms,
        }
        graph_context_terms = {
            method["name"],
            *(item["name"] for item in technologies),
        }
        tool_context_terms = {tool["name"] for tool in tools}
        available_tools = {tool["name"] for tool in tools}
        matched_templates = [
            template
            for template in TOOL_CHAIN_TEMPLATES
            if self._template_matches(template["cues"], user_context_terms)
        ]
        if not matched_templates:
            matched_templates = [
                template
                for template in TOOL_CHAIN_TEMPLATES
                if self._template_matches(template["cues"], graph_context_terms)
            ]
        if not matched_templates:
            matched_templates = [
                template
                for template in TOOL_CHAIN_TEMPLATES
                if self._template_matches(template["cues"], tool_context_terms)
            ]
        if not matched_templates:
            matched_templates = TOOL_CHAIN_TEMPLATES[:2]

        no_programming = any(word in constraints for word in ["不会编程", "不编程", "低代码", "少代码"])
        easy = any(word in constraints for word in ["简单", "入门", "学习曲线低", "易上手"])

        def template_key(template: dict) -> tuple[int, int, int, int, str]:
            level = template.get("level")
            user_hits = self._template_hit_count(template["cues"], user_context_terms)
            graph_hits = self._template_hit_count(template["cues"], graph_context_terms)
            tool_hits = self._template_hit_count(template["cues"], tool_context_terms)
            if (no_programming or easy) and level == "beginner":
                level_rank = 0
            elif level == "publishing":
                level_rank = 1
            elif level == "advanced":
                level_rank = 3
            else:
                level_rank = 2
            return (-user_hits, -graph_hits, -tool_hits, level_rank, template["name"])

        chains: list[str] = []
        for template in sorted(matched_templates, key=template_key):
            stage_texts = []
            for stage_name, candidates in template["stages"]:
                chosen = self._choose_stage_tools(candidates, available_tools, constraints)
                stage_texts.append(f"{stage_name}（{' / '.join(chosen)}）")
            chains.append(f"{template['name']}：{' -> '.join(stage_texts)}")
            if len(chains) >= 4:
                break

        if not chains:
            tool_names = [tool["name"] for tool in tools[:4]]
            tech_names = [tech["name"] for tech in technologies[:3]]
            if tech_names or tool_names:
                chains.append(
                    f"基础工具链｜{method['name']}：方法确认（{method['name']}） -> 技术实现（{' / '.join(tech_names) or '待定'}） -> 工具操作（{' / '.join(tool_names) or '待定'}）"
                )
            else:
                chains.append(f"基础工具链｜{method['name']}：先整理数据表，再根据成果形式补充可视化或数据库工具")
        return self._unique(chains)

    def _template_matches(self, cues: set[str], context_terms: set[str]) -> bool:
        return self._template_hit_count(cues, context_terms) > 0

    def _template_hit_count(self, cues: set[str], context_terms: set[str]) -> int:
        hits = 0
        for cue in cues:
            for term in context_terms:
                if cue and term and (cue in term or term in cue):
                    hits += 1
                    break
        return hits

    def _choose_stage_tools(
        self,
        candidates: list[str],
        available_tools: set[str],
        constraints: str,
    ) -> list[str]:
        generic = {"表格/CSV", "实体表", "关系表", "人工校对"}
        no_programming = any(word in constraints for word in ["不会编程", "不编程", "低代码", "少代码"])
        easy = any(word in constraints for word in ["简单", "入门", "学习曲线低", "易上手"])

        def candidate_key(name: str) -> tuple[int, int, str]:
            roles = TOOL_ROLE_BY_NAME.get(name, set())
            is_available = name in available_tools or name in generic
            is_low_code = "low_code" in roles or name in generic
            if (no_programming or easy) and is_low_code:
                ease_rank = 0
            elif "advanced" in roles:
                ease_rank = 2
            else:
                ease_rank = 1
            return (0 if is_available else 1, ease_rank, name)

        sorted_candidates = sorted(candidates, key=candidate_key)
        chosen: list[str] = []
        for name in sorted_candidates:
            if name not in chosen:
                chosen.append(name)
            if len(chosen) >= 2:
                break
        return chosen or candidates[:1]

    def _path(self, method: dict, technologies: list[dict], tools: list[dict]) -> list[str]:
        path = [f"方法:{method['name']}"]
        path.extend(f"技术:{item['name']}" for item in technologies[:4])
        path.extend(f"工具:{item['name']}" for item in tools[:4])
        return path

    def _reference_line(self, doc: RecommendationEvidence) -> str:
        authors = "，".join(doc.authors[:3])
        year = f"，{doc.publication_year}" if doc.publication_year else ""
        prefix = f"{authors}：" if authors else ""
        snippet = doc.evidence_texts[0] if doc.evidence_texts else ""
        suffix = f"。证据：{snippet}" if snippet else ""
        return f"{prefix}{doc.title}{year}{suffix}"

    def _entity_read(self, row: dict) -> KnowledgeEntityRead:
        return KnowledgeEntityRead(
            id=row["id"],
            entity_type=row["entity_type"],
            name=row["name"],
            description=row.get("description"),
            aliases=row.get("aliases", []),
            metadata=row.get("metadata", {}),
            frequency=row.get("frequency", 0),
        )

    def _entity_type_label(self, entity_type: str) -> str:
        return ENTITY_TYPE_LABELS.get(entity_type, entity_type)

    def _unique(self, values: list[str]) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for value in values:
            if value and value not in seen:
                seen.add(value)
                result.append(value)
        return result


recommendation_service = RecommendationService()

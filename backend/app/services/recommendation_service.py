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
)
from app.services.knowledge_extraction_service import knowledge_extraction_service
from app.services.knowledge_ontology import (
    METHOD_INBOUND_RELATIONS,
    METHOD_TECH_RELATION,
    METHOD_TOOL_RELATION,
    RECOMMENDATION_INPUT_TYPES,
    TECH_TOOL_RELATION,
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

        method_rows = [row for row in entity_rows if row["entity_type"] == "method"]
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

            if entity_type == "method":
                method_scores[entity_id] += 90
                method_reasons[entity_id].append("需求中直接提到了该方法")
                method_docs[entity_id].update(entity_docs.get(entity_id, set()))
                continue

            if entity_type == "technology":
                for method_id, relation in relation_index["tech_to_methods"].get(entity_id, {}).items():
                    method_scores[method_id] += 45 + relation.weight
                    method_reasons[method_id].append(f"匹配到技术：{entity['name']}")
                    method_docs[method_id].update(self._relation_docs(relation, entity_docs, entity_id, method_id))
                continue

            if entity_type == "tool":
                for method_id, relation in relation_index["tool_to_methods"].get(entity_id, {}).items():
                    method_scores[method_id] += 42 + relation.weight
                    method_reasons[method_id].append(f"匹配到工具：{entity['name']}")
                    method_docs[method_id].update(self._relation_docs(relation, entity_docs, entity_id, method_id))
                continue

            for method_id, relation in relation_index["input_to_methods"].get(entity_id, {}).items():
                method_scores[method_id] += 55 + relation.weight
                method_reasons[method_id].append(f"匹配到{entity_type}：{entity['name']}")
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

            if relation.relation_type in METHOD_INBOUND_RELATIONS and target["entity_type"] == "method":
                index["input_to_methods"][source["id"]][target["id"]] = relation
                index["method_relations"][target["id"]].append(relation)

            if relation.relation_type == METHOD_TECH_RELATION and source["entity_type"] == "method":
                index["method_to_technologies"][source["id"]][target["id"]] = target
                index["tech_to_methods"][target["id"]][source["id"]] = relation
                index["method_relations"][source["id"]].append(relation)

            if relation.relation_type == METHOD_TOOL_RELATION and source["entity_type"] == "method":
                index["method_to_tools"][source["id"]][target["id"]] = target
                index["tool_to_methods"][target["id"]][source["id"]] = relation
                index["method_relations"][source["id"]].append(relation)

            if relation.relation_type in {TECH_TOOL_RELATION, "compatible_with"} and source["entity_type"] == "technology":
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
                    toolchain=self._toolchain(method, technologies, tools),
                    path=self._path(method, technologies, tools),
                    constraint_matches=constraint_matches,
                    reasons=self._unique(reasons)[:6],
                    evidence_documents=evidence,
                )
            )
        return sorted(plans, key=lambda item: item.score, reverse=True)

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

    def _toolchain(self, method: dict, technologies: list[dict], tools: list[dict]) -> list[str]:
        if not technologies and not tools:
            return [method["name"]]
        chain: list[str] = []
        for tech in technologies[:4]:
            related_tools = [tool["name"] for tool in tools[:6]]
            if related_tools:
                chain.append(f"{method['name']} -> {tech['name']} -> {' / '.join(related_tools[:3])}")
            else:
                chain.append(f"{method['name']} -> {tech['name']}")
        if not chain and tools:
            chain.append(f"{method['name']} -> {' / '.join(tool['name'] for tool in tools[:3])}")
        return chain

    def _path(self, method: dict, technologies: list[dict], tools: list[dict]) -> list[str]:
        path = [f"方法:{method['name']}"]
        path.extend(f"技术:{item['name']}" for item in technologies[:4])
        path.extend(f"工具:{item['name']}" for item in tools[:4])
        return path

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

    def _unique(self, values: list[str]) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for value in values:
            if value and value not in seen:
                seen.add(value)
                result.append(value)
        return result


recommendation_service = RecommendationService()

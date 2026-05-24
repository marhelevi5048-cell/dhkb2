from __future__ import annotations

import re
import uuid
from math import log
from collections import defaultdict
from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.schemas.knowledge import KnowledgeEntityRead, RecommendationEvidence, RecommendationPlan, SolutionReportRequest
from app.services.local_vector_service import local_vector_service
from app.services.vector_cache_service import vector_chunk_cache_service


@dataclass
class ChunkHit:
    document: Document
    chunk: DocumentChunk
    score: int
    snippet: str
    vector_similarity: float = 0.0


EVIDENCE_PATTERNS = [
    r"本文(采用|构建|提出|利用|通过|设计|实现|分析)",
    r"(采用|利用|借助|基于).{0,18}(方法|技术|工具|平台|模型|算法|知识图谱|可视化)",
    r"(构建|建立|形成).{0,18}(知识图谱|数据库|关系网络|平台|模型|体系)",
    r"(进行|实现|完成).{0,18}(可视化|分析|挖掘|识别|标注|建模)",
    r"(研究发现|结果表明|实验结果|案例表明|实践表明)",
    r"(技术路线|研究路径|实现路径|操作流程|处理流程)",
]

NOISY_PATTERNS = [
    r"^第[一二三四五六七八九十\d]+[章节]",
    r"目录|参考文献|致谢|攻读.*学位|声明|摘要\s*$",
    r"Digital Humanities Awards",
]


class RagRetrievalService:
    """Lightweight local RAG retrieval over stored document chunks.

    This is intentionally model-free for now: it combines lexical matching,
    graph-derived terms and a local sparse-vector similarity stored in
    `document_chunks.metadata`. It can later be replaced or complemented by
    pgvector without changing the report pipeline.
    """

    async def retrieve(
        self,
        db: AsyncSession,
        *,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
        max_documents: int = 6,
        snippets_per_document: int = 2,
    ) -> list[RecommendationEvidence]:
        core_terms = self._core_terms(request=request, parsed_entities=parsed_entities)
        graph_terms = self._graph_terms(plans)
        terms = self._query_terms(request=request, parsed_entities=parsed_entities, plans=plans)
        query_vector = local_vector_service.embed_query(
            local_vector_service.query_text(
                question=request.question,
                constraints=request.constraints,
                entity_names=[entity.name for entity in parsed_entities],
                graph_terms=graph_terms,
            )
        )
        if not terms and not local_vector_service.has_query_vector(query_vector):
            return []

        candidates = await self._hybrid_candidate_chunks(db, terms, query_vector)
        hits = [
            hit
            for hit in (
                self._score_chunk(
                    document,
                    chunk,
                    terms,
                    core_terms,
                    graph_terms,
                    vector_similarity=vector_similarity,
                )
                for document, chunk, vector_similarity in candidates
            )
            if hit and hit.score > 0
        ]
        hits.sort(
            key=lambda hit: (
                -hit.score,
                -hit.vector_similarity,
                hit.document.title,
                hit.chunk.chunk_index,
            )
        )

        grouped: dict[uuid.UUID, list[ChunkHit]] = defaultdict(list)
        for hit in hits:
            bucket = grouped[hit.document.id]
            if len(bucket) >= snippets_per_document:
                continue
            if any(self._too_similar(hit.snippet, existing.snippet) for existing in bucket):
                continue
            bucket.append(hit)
            if len(grouped) >= max_documents and all(len(values) >= snippets_per_document for values in grouped.values()):
                break

        evidence: list[RecommendationEvidence] = []
        for document_id, doc_hits in sorted(
            grouped.items(),
            key=lambda item: (-sum(hit.score for hit in item[1]), item[1][0].document.title),
        )[:max_documents]:
            document = doc_hits[0].document
            evidence.append(
                RecommendationEvidence(
                    document_id=document_id,
                    title=document.title,
                    authors=[str(author) for author in (document.authors or []) if str(author).strip()],
                    publication_year=document.publication_year,
                    source=document.source,
                    evidence_texts=[hit.snippet for hit in doc_hits],
                    relation="hybrid_rag_retrieval",
                )
            )
        return evidence

    def _core_terms(
        self,
        *,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
    ) -> list[str]:
        values = [request.question, request.constraints or ""]
        values.extend(entity.name for entity in parsed_entities)
        terms: list[str] = []
        for value in values:
            terms.extend(self._split_terms(value))
        return self._unique_terms(terms)[:14]

    def _graph_terms(self, plans: list[RecommendationPlan]) -> list[str]:
        terms: list[str] = []
        for plan in plans[:3]:
            terms.append(plan.method.name)
            terms.extend(item.name for item in plan.technologies[:5])
            terms.extend(item.name for item in plan.tools[:5])
        return self._unique_terms(terms)[:18]

    async def _hybrid_candidate_chunks(
        self,
        db: AsyncSession,
        terms: list[str],
        query_vector: dict,
    ) -> list[tuple[Document, DocumentChunk, float]]:
        merged: dict[uuid.UUID, tuple[Document, DocumentChunk, float]] = {}

        for document, chunk in await self._candidate_chunks(db, terms):
            merged[chunk.id] = (document, chunk, 0.0)

        for document, chunk, similarity in await self._vector_candidate_chunks(db, query_vector):
            existing = merged.get(chunk.id)
            if existing:
                merged[chunk.id] = (existing[0], existing[1], max(existing[2], similarity))
            else:
                merged[chunk.id] = (document, chunk, similarity)

        return list(merged.values())

    async def _candidate_chunks(
        self,
        db: AsyncSession,
        terms: list[str],
    ) -> list[tuple[Document, DocumentChunk]]:
        search_terms = [term for term in terms if len(term) >= 2][:18]
        conditions = [DocumentChunk.content.ilike(f"%{term}%") for term in search_terms]
        title_conditions = [Document.title.ilike(f"%{term}%") for term in search_terms[:10]]
        if not conditions and not title_conditions:
            return []

        result = await db.execute(
            select(Document, DocumentChunk)
            .join(DocumentChunk, DocumentChunk.document_id == Document.id)
            .where(
                Document.deleted_at.is_(None),
                DocumentChunk.content.is_not(None),
                or_(*(conditions + title_conditions)),
            )
            .limit(800)
        )
        return list(result.all())

    async def _vector_candidate_chunks(
        self,
        db: AsyncSession,
        query_vector: dict,
        limit: int = 500,
    ) -> list[tuple[Document, DocumentChunk, float]]:
        if not local_vector_service.has_query_vector(query_vector):
            return []

        cached_hits = await vector_chunk_cache_service.search(db, query_vector, limit=limit)
        if cached_hits:
            return cached_hits

        result = await db.execute(
            select(Document, DocumentChunk)
            .join(DocumentChunk, DocumentChunk.document_id == Document.id)
            .where(Document.deleted_at.is_(None), DocumentChunk.content.is_not(None))
        )

        hits: list[tuple[Document, DocumentChunk, float]] = []
        for document, chunk in result.all():
            similarity = local_vector_service.hybrid_similarity(query_vector, chunk.metadata_)
            if similarity > 0:
                hits.append((document, chunk, similarity))

        hits.sort(key=lambda item: (-item[2], item[0].title, item[1].chunk_index))
        return hits[:limit]

    def _query_terms(
        self,
        *,
        request: SolutionReportRequest,
        parsed_entities: list[KnowledgeEntityRead],
        plans: list[RecommendationPlan],
    ) -> list[str]:
        values: list[str] = [request.question, request.constraints or ""]
        values.extend(entity.name for entity in parsed_entities)
        for plan in plans[:3]:
            values.append(plan.method.name)
            values.extend(item.name for item in plan.technologies[:5])
            values.extend(item.name for item in plan.tools[:5])
            values.extend(plan.reasons[:4])

        terms: list[str] = []
        for value in values:
            terms.extend(self._split_terms(value))

        return self._unique_terms(terms)

    def _split_terms(self, value: str) -> list[str]:
        value = " ".join(str(value or "").split())
        if not value:
            return []

        terms: list[str] = []
        terms.extend(re.findall(r"[A-Za-z][A-Za-z0-9+_.-]{1,40}", value))
        terms.extend(re.findall(r"[\u4e00-\u9fff]{2,12}", value))

        phrase_patterns = [
            r"[\u4e00-\u9fffA-Za-z0-9]+(?:知识图谱|关系网络|文本挖掘|数据可视化|可视化|实体识别|社会网络分析|空间分析|数字人文)[\u4e00-\u9fffA-Za-z0-9]*",
            r"(?:人物|地点|机构|事件|文本|档案|古籍|非遗|图像|地图|地方志|日记|史料)[\u4e00-\u9fff]{0,8}",
        ]
        for pattern in phrase_patterns:
            terms.extend(re.findall(pattern, value))

        stop_words = {
            "我想",
            "希望",
            "优先",
            "研究",
            "任务",
            "方案",
            "推荐",
            "工具",
            "方法",
            "数字人文",
            "低代码",
            "开源",
            "学习曲线",
        }
        return [term.strip(" ，,。.;；:：()（）[]【】") for term in terms if term.strip() and term not in stop_words]

    def _unique_terms(self, terms: list[str]) -> list[str]:
        result: list[str] = []
        seen: set[str] = set()
        for term in sorted(terms, key=lambda item: (-len(item), item.lower())):
            normalized = term.lower()
            if normalized in seen:
                continue
            if len(term) < 2 or len(term) > 42:
                continue
            seen.add(normalized)
            result.append(term)
        return result[:36]

    def _score_chunk(
        self,
        document: Document,
        chunk: DocumentChunk,
        terms: list[str],
        core_terms: list[str],
        graph_terms: list[str],
        *,
        vector_similarity: float = 0.0,
    ) -> ChunkHit | None:
        content = " ".join(str(chunk.content or "").split())
        if not content:
            return None
        if self._is_reference_like(content):
            return None

        title = str(document.title or "")
        score = 0.0
        matched_terms: list[str] = []
        matched_core_terms: list[str] = []
        matched_graph_terms: list[str] = []
        lowered = content.lower()
        title_lowered = title.lower()

        for term in terms:
            term_lowered = term.lower()
            count = lowered.count(term_lowered)
            if count:
                matched_terms.append(term)
                score += self._bm25_term_score(
                    term=term,
                    count=count,
                    chunk_length=len(content),
                    title_hit=term_lowered in title_lowered,
                )
            if term_lowered in title_lowered:
                score += 12

        for term in core_terms:
            term_lowered = term.lower()
            if term_lowered in lowered or term_lowered in title_lowered:
                matched_core_terms.append(term)

        if self._needs_person_relation_focus(core_terms) and not self._has_person_relation_context(f"{title}\n{content}"):
            return None

        for term in graph_terms:
            term_lowered = term.lower()
            if term_lowered in lowered or term_lowered in title_lowered:
                matched_graph_terms.append(term)

        if not matched_terms and vector_similarity < 0.08:
            return None
        if core_terms and not matched_core_terms and vector_similarity < 0.12:
            return None

        score += len(matched_core_terms) * 22
        score += len(matched_graph_terms) * 10
        score += self._title_relevance(title=title, terms=[*core_terms, *graph_terms])
        score += vector_similarity * 120

        quality_score = self._evidence_quality_score(content)
        if quality_score < -10:
            return None
        score += quality_score
        if len(content) < 80:
            score -= 6

        snippet_terms = [*matched_core_terms, *matched_graph_terms, *matched_terms]
        if not snippet_terms:
            snippet_terms = [*core_terms[:3], *graph_terms[:3]]
        snippet = self._snippet(content, snippet_terms)
        if self._evidence_quality_score(snippet) < -8:
            return None
        return ChunkHit(
            document=document,
            chunk=chunk,
            score=int(round(score)),
            snippet=snippet,
            vector_similarity=vector_similarity,
        )

    def _bm25_term_score(self, term: str, count: int, chunk_length: int, title_hit: bool) -> float:
        k1 = 1.5
        b = 0.75
        avgdl = 900
        tf = min(count, 8)
        length_norm = 1 - b + b * (chunk_length / avgdl)
        term_weight = 1.0 + min(len(term), 12) / 8
        if re.search(r"[\u4e00-\u9fff]{4,}", term):
            term_weight += 0.8
        if title_hit:
            term_weight += 0.8
        return term_weight * ((tf * (k1 + 1)) / (tf + k1 * length_norm)) * 10

    def _title_relevance(self, title: str, terms: list[str]) -> int:
        title_lowered = title.lower()
        score = 0
        for term in terms:
            if term.lower() in title_lowered:
                score += 18 if len(term) >= 4 else 8
        return min(score, 50)

    def _evidence_quality_score(self, content: str) -> int:
        score = 0
        for pattern in EVIDENCE_PATTERNS:
            if re.search(pattern, content):
                score += 12
        for pattern in NOISY_PATTERNS:
            if re.search(pattern, content, re.I):
                score -= 18
        if re.search(r"(方法|技术|工具|平台|知识图谱|可视化|实体|关系|数据|模型)", content):
            score += 8
        if re.search(r"(目录|参考文献)", content[:80]):
            score -= 20
        if self._is_reference_like(content):
            score -= 35
        if len(re.findall(r"\.{3,}|…{2,}", content)) >= 2:
            score -= 6
        if len(content) > 1200:
            score -= int(log(len(content) / 1200 + 1) * 4)
        return score

    def _is_reference_like(self, content: str) -> bool:
        head = content[:1000]
        if re.search(r"^(参考文献|references)\b", head, re.I):
            return True

        numbered_refs = len(re.findall(r"\[\d{1,3}\]", head))
        literature_types = len(re.findall(r"\[(?:J|M|D|C|N|EB/OL|OL)\]", head))
        journal_years = len(re.findall(r"\d{4}(?:\(\d{1,2}\)|,\d{1,3})", head))
        ref_sources = len(
            re.findall(
                r"(学报|图书馆|图书情报|情报杂志|档案|硕士学位论文|博士学位论文|出版社)",
                head,
            )
        )
        return bool(
            (numbered_refs >= 3 and literature_types >= 2)
            or (literature_types >= 4 and journal_years >= 3)
            or (numbered_refs >= 4 and ref_sources >= 3)
        )

    def _needs_person_relation_focus(self, core_terms: list[str]) -> bool:
        text = " ".join(core_terms)
        return "人物" in text and ("关系" in text or "可视化" in text or "网络" in text)

    def _has_person_relation_context(self, content: str) -> bool:
        return bool(
            re.search(r"(人物关系|人物.{0,8}关系|关系网络|社会网络|同现关系|共现关系|中心性|人物.{0,8}可视化|历史人物)", content)
        )

    def _snippet(self, content: str, matched_terms: list[str]) -> str:
        anchor_positions = [
            content.find(term)
            for term in matched_terms
            if term and content.find(term) >= 0
        ]
        start = max(min(anchor_positions) - 80, 0) if anchor_positions else 0
        end = min(start + 260, len(content))
        snippet = content[start:end].strip(" ，,。.;；")
        if start > 0:
            snippet = f"...{snippet}"
        if end < len(content):
            snippet = f"{snippet}..."
        return snippet

    def _too_similar(self, left: str, right: str) -> bool:
        left_set = set(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", left))
        right_set = set(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]{2,}", right))
        if not left_set or not right_set:
            return False
        overlap = len(left_set & right_set) / max(len(left_set | right_set), 1)
        return overlap > 0.72


rag_retrieval_service = RagRetrievalService()

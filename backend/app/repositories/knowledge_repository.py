import uuid
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_entity_mention import DocumentEntityMention
from app.models.extraction_candidate import ExtractionCandidate
from app.models.knowledge_entity import KnowledgeEntity
from app.models.knowledge_relation import KnowledgeRelation


class KnowledgeRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def clear_document_results(self, document_id: uuid.UUID) -> None:
        await self.clear_document_candidates(document_id)
        await self.db.execute(
            delete(KnowledgeRelation).where(KnowledgeRelation.document_id == document_id)
        )
        await self.db.execute(
            delete(DocumentEntityMention).where(DocumentEntityMention.document_id == document_id)
        )
        await self.db.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
        )

    async def clear_document_candidates(self, document_id: uuid.UUID) -> None:
        await self.db.execute(
            delete(ExtractionCandidate).where(ExtractionCandidate.document_id == document_id)
        )

    async def create_chunks(self, document_id: uuid.UUID, chunks: list[dict]) -> list[DocumentChunk]:
        rows: list[DocumentChunk] = []
        for chunk in chunks:
            row = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk["chunk_index"],
                page_number=chunk.get("page_number"),
                content=chunk["content"],
                token_count=chunk.get("token_count"),
                metadata_=chunk.get("metadata", {}),
            )
            self.db.add(row)
            rows.append(row)
        await self.db.flush()
        for row in rows:
            await self.db.refresh(row)
        return rows

    async def get_or_create_entity(
        self,
        entity_type: str,
        name: str,
        aliases: list | None = None,
        description: str | None = None,
        metadata: dict | None = None,
    ) -> KnowledgeEntity:
        result = await self.db.execute(
            select(KnowledgeEntity).where(
                KnowledgeEntity.entity_type == entity_type,
                KnowledgeEntity.name == name,
            )
        )
        entity = result.scalar_one_or_none()
        if entity:
            changed = False
            if aliases and not entity.aliases:
                entity.aliases = aliases
                changed = True
            if description and not entity.description:
                entity.description = description
                changed = True
            if metadata and not entity.metadata_:
                entity.metadata_ = metadata
                changed = True
            if changed:
                entity.updated_at = datetime.now(timezone.utc)
                await self.db.flush()
                await self.db.refresh(entity)
            return entity

        entity = KnowledgeEntity(
            entity_type=entity_type,
            name=name,
            aliases=aliases or [],
            description=description,
            metadata_=metadata or {},
        )
        self.db.add(entity)
        await self.db.flush()
        await self.db.refresh(entity)
        return entity

    async def create_mention(
        self,
        document_id: uuid.UUID,
        chunk_id: uuid.UUID | None,
        entity_id: uuid.UUID,
        frequency: int,
        evidence_text: str | None,
        metadata: dict | None = None,
    ) -> DocumentEntityMention:
        mention = DocumentEntityMention(
            document_id=document_id,
            chunk_id=chunk_id,
            entity_id=entity_id,
            frequency=frequency,
            evidence_text=evidence_text,
            metadata_=metadata or {},
        )
        self.db.add(mention)
        await self.db.flush()
        await self.db.refresh(mention)
        return mention

    async def create_relation(
        self,
        source_entity_id: uuid.UUID,
        target_entity_id: uuid.UUID,
        relation_type: str,
        weight: int,
        document_id: uuid.UUID | None,
        chunk_id: uuid.UUID | None,
        evidence_text: str | None,
        metadata: dict | None = None,
    ) -> KnowledgeRelation:
        relation = KnowledgeRelation(
            source_entity_id=source_entity_id,
            target_entity_id=target_entity_id,
            relation_type=relation_type,
            weight=weight,
            document_id=document_id,
            chunk_id=chunk_id,
            evidence_text=evidence_text,
            metadata_=metadata or {},
        )
        self.db.add(relation)
        await self.db.flush()
        await self.db.refresh(relation)
        return relation

    async def create_extraction_candidates(
        self,
        document_id: uuid.UUID,
        candidates: list[dict],
        chunk_id_map: dict[int, uuid.UUID],
    ) -> list[ExtractionCandidate]:
        rows: list[ExtractionCandidate] = []
        for item in candidates:
            row = ExtractionCandidate(
                document_id=document_id,
                chunk_id=chunk_id_map.get(item.get("chunk_index")),
                candidate_type=item["candidate_type"],
                status=item.get("status", "pending"),
                source=item.get("source", "term_mining"),
                confidence=int(item.get("confidence") or 50),
                entity_type=item.get("entity_type"),
                name=item.get("name"),
                relation_type=item.get("relation_type"),
                source_name=item.get("source_name"),
                source_type=item.get("source_type"),
                target_name=item.get("target_name"),
                target_type=item.get("target_type"),
                evidence_text=item.get("evidence_text"),
                reason=item.get("reason"),
                metadata_=item.get("metadata", {}),
            )
            self.db.add(row)
            rows.append(row)
        await self.db.flush()
        return rows

    async def list_extraction_candidates(
        self,
        document_id: uuid.UUID | None = None,
        status: str | None = None,
        candidate_type: str | None = None,
        entity_type: str | None = None,
        keyword: str | None = None,
        min_confidence: int | None = None,
        limit: int = 200,
    ) -> list[ExtractionCandidate]:
        q = select(ExtractionCandidate)
        if document_id:
            q = q.where(ExtractionCandidate.document_id == document_id)
        if status:
            q = q.where(ExtractionCandidate.status == status)
        if candidate_type:
            q = q.where(ExtractionCandidate.candidate_type == candidate_type)
        if entity_type:
            q = q.where(
                or_(
                    ExtractionCandidate.entity_type == entity_type,
                    ExtractionCandidate.source_type == entity_type,
                    ExtractionCandidate.target_type == entity_type,
                )
            )
        if keyword:
            pattern = f"%{keyword}%"
            q = q.where(
                or_(
                    ExtractionCandidate.name.ilike(pattern),
                    ExtractionCandidate.source_name.ilike(pattern),
                    ExtractionCandidate.target_name.ilike(pattern),
                    ExtractionCandidate.evidence_text.ilike(pattern),
                    ExtractionCandidate.reason.ilike(pattern),
                )
            )
        if min_confidence is not None:
            q = q.where(ExtractionCandidate.confidence >= min_confidence)
        q = q.order_by(ExtractionCandidate.confidence.desc(), ExtractionCandidate.created_at.desc()).limit(limit)
        result = await self.db.execute(q)
        return list(result.scalars().all())

    async def review_extraction_candidates(
        self,
        candidate_ids: list[uuid.UUID],
        status: str,
    ) -> list[ExtractionCandidate]:
        rows: list[ExtractionCandidate] = []
        for candidate_id in candidate_ids:
            row = await self.review_extraction_candidate(candidate_id, status)
            if row:
                rows.append(row)
        return rows

    async def review_extraction_candidate(
        self,
        candidate_id: uuid.UUID,
        status: str,
    ) -> ExtractionCandidate | None:
        result = await self.db.execute(
            select(ExtractionCandidate).where(ExtractionCandidate.id == candidate_id)
        )
        candidate = result.scalar_one_or_none()
        if not candidate:
            return None

        if status == "accepted" and candidate.status != "accepted":
            await self._accept_extraction_candidate(candidate)

        candidate.status = status
        candidate.updated_at = datetime.now(timezone.utc)
        candidate.metadata_ = {
            **(candidate.metadata_ or {}),
            "reviewed_at": candidate.updated_at.isoformat(),
            "review_status": status,
        }
        await self.db.flush()
        await self.db.refresh(candidate)
        return candidate

    async def _accept_extraction_candidate(self, candidate: ExtractionCandidate) -> None:
        if candidate.candidate_type == "entity":
            if not candidate.entity_type or not candidate.name:
                raise ValueError("候选实体缺少类型或名称")
            entity = await self.get_or_create_entity(
                entity_type=candidate.entity_type,
                name=candidate.name,
                description=candidate.reason,
                metadata={
                    "source": "reviewed_extraction_candidate",
                    "candidate_id": str(candidate.id),
                    "confidence": candidate.confidence,
                },
            )
            await self._create_or_update_candidate_mention(candidate, entity.id)
            return

        if candidate.candidate_type == "relation":
            required = [
                candidate.source_type,
                candidate.source_name,
                candidate.target_type,
                candidate.target_name,
                candidate.relation_type,
            ]
            if not all(required):
                raise ValueError("候选关系缺少来源、目标或关系类型")
            source_entity = await self.get_or_create_entity(
                entity_type=candidate.source_type or "unknown",
                name=candidate.source_name or "",
                metadata={
                    "source": "reviewed_extraction_candidate",
                    "candidate_id": str(candidate.id),
                },
            )
            target_entity = await self.get_or_create_entity(
                entity_type=candidate.target_type or "unknown",
                name=candidate.target_name or "",
                metadata={
                    "source": "reviewed_extraction_candidate",
                    "candidate_id": str(candidate.id),
                },
            )
            await self._create_or_update_candidate_relation(
                candidate,
                source_entity.id,
                target_entity.id,
            )
            return

        raise ValueError(f"不支持的候选类型: {candidate.candidate_type}")

    async def _create_or_update_candidate_mention(
        self,
        candidate: ExtractionCandidate,
        entity_id: uuid.UUID,
    ) -> DocumentEntityMention:
        result = await self.db.execute(
            select(DocumentEntityMention).where(
                DocumentEntityMention.document_id == candidate.document_id,
                DocumentEntityMention.chunk_id == candidate.chunk_id,
                DocumentEntityMention.entity_id == entity_id,
            )
        )
        mention = result.scalar_one_or_none()
        if mention:
            mention.frequency += 1
            if not mention.evidence_text:
                mention.evidence_text = candidate.evidence_text
            mention.metadata_ = {
                **(mention.metadata_ or {}),
                "reviewed_candidate_id": str(candidate.id),
                "candidate_confidence": candidate.confidence,
            }
            await self.db.flush()
            await self.db.refresh(mention)
            return mention

        return await self.create_mention(
            document_id=candidate.document_id,
            chunk_id=candidate.chunk_id,
            entity_id=entity_id,
            frequency=1,
            evidence_text=candidate.evidence_text,
            metadata={
                "source": "reviewed_extraction_candidate",
                "candidate_id": str(candidate.id),
                "candidate_confidence": candidate.confidence,
            },
        )

    async def _create_or_update_candidate_relation(
        self,
        candidate: ExtractionCandidate,
        source_entity_id: uuid.UUID,
        target_entity_id: uuid.UUID,
    ) -> KnowledgeRelation:
        result = await self.db.execute(
            select(KnowledgeRelation).where(
                KnowledgeRelation.source_entity_id == source_entity_id,
                KnowledgeRelation.target_entity_id == target_entity_id,
                KnowledgeRelation.relation_type == candidate.relation_type,
                KnowledgeRelation.document_id == candidate.document_id,
                KnowledgeRelation.chunk_id == candidate.chunk_id,
            )
        )
        relation = result.scalar_one_or_none()
        weight = max(1, min(10, candidate.confidence // 10))
        if relation:
            relation.weight = max(relation.weight, weight)
            if not relation.evidence_text:
                relation.evidence_text = candidate.evidence_text
            relation.metadata_ = {
                **(relation.metadata_ or {}),
                "reviewed_candidate_id": str(candidate.id),
                "candidate_confidence": candidate.confidence,
            }
            await self.db.flush()
            await self.db.refresh(relation)
            return relation

        return await self.create_relation(
            source_entity_id=source_entity_id,
            target_entity_id=target_entity_id,
            relation_type=candidate.relation_type or "related_to",
            weight=weight,
            document_id=candidate.document_id,
            chunk_id=candidate.chunk_id,
            evidence_text=candidate.evidence_text,
            metadata={
                "source": "reviewed_extraction_candidate",
                "candidate_id": str(candidate.id),
                "candidate_confidence": candidate.confidence,
            },
        )

    async def list_entities(self, entity_type: str | None = None, keyword: str | None = None) -> list[dict]:
        q = (
            select(KnowledgeEntity, func.coalesce(func.sum(DocumentEntityMention.frequency), 0).label("frequency"))
            .outerjoin(DocumentEntityMention, DocumentEntityMention.entity_id == KnowledgeEntity.id)
            .group_by(KnowledgeEntity.id)
            .order_by(func.coalesce(func.sum(DocumentEntityMention.frequency), 0).desc(), KnowledgeEntity.name.asc())
        )
        if entity_type:
            q = q.where(KnowledgeEntity.entity_type == entity_type)
        if keyword:
            q = q.where(KnowledgeEntity.name.ilike(f"%{keyword}%"))
        result = await self.db.execute(q)
        return [
            {
                "id": entity.id,
                "entity_type": entity.entity_type,
                "name": entity.name,
                "description": entity.description,
                "aliases": entity.aliases,
                "metadata": entity.metadata_,
                "frequency": int(frequency or 0),
            }
            for entity, frequency in result.all()
        ]

    async def list_relations(self, relation_type: str | None = None) -> list[KnowledgeRelation]:
        q = select(KnowledgeRelation).options(
            selectinload(KnowledgeRelation.source_entity),
            selectinload(KnowledgeRelation.target_entity),
        )
        if relation_type:
            q = q.where(KnowledgeRelation.relation_type == relation_type)
        q = q.order_by(KnowledgeRelation.weight.desc(), KnowledgeRelation.created_at.desc())
        result = await self.db.execute(q)
        return list(result.scalars().all())

    async def get_document_knowledge(self, document_id: uuid.UUID) -> dict:
        chunks_result = await self.db.execute(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index.asc())
        )
        mentions_result = await self.db.execute(
            select(DocumentEntityMention)
            .options(selectinload(DocumentEntityMention.entity))
            .where(DocumentEntityMention.document_id == document_id)
            .order_by(DocumentEntityMention.created_at.asc())
        )
        relations_result = await self.db.execute(
            select(KnowledgeRelation)
            .options(
                selectinload(KnowledgeRelation.source_entity),
                selectinload(KnowledgeRelation.target_entity),
            )
            .where(KnowledgeRelation.document_id == document_id)
            .order_by(KnowledgeRelation.weight.desc())
        )
        candidates_result = await self.db.execute(
            select(ExtractionCandidate)
            .where(ExtractionCandidate.document_id == document_id)
            .order_by(ExtractionCandidate.confidence.desc(), ExtractionCandidate.created_at.desc())
        )
        return {
            "chunks": list(chunks_result.scalars().all()),
            "mentions": list(mentions_result.scalars().all()),
            "relations": list(relations_result.scalars().all()),
            "candidates": list(candidates_result.scalars().all()),
        }

    async def list_documents_by_ids(self, document_ids: set[uuid.UUID]) -> dict[uuid.UUID, Document]:
        if not document_ids:
            return {}
        result = await self.db.execute(select(Document).where(Document.id.in_(document_ids)))
        return {doc.id: doc for doc in result.scalars().all()}

    async def recommendation_graph(self) -> dict:
        entities = await self.list_entities()
        relations = await self.list_relations()
        mentions_result = await self.db.execute(
            select(DocumentEntityMention).options(selectinload(DocumentEntityMention.entity))
        )
        mentions = list(mentions_result.scalars().all())
        by_entity_frequency: dict[uuid.UUID, int] = defaultdict(int)
        by_entity_docs: dict[uuid.UUID, set[uuid.UUID]] = defaultdict(set)
        for mention in mentions:
            by_entity_frequency[mention.entity_id] += mention.frequency
            by_entity_docs[mention.entity_id].add(mention.document_id)
        return {
            "entities": entities,
            "relations": relations,
            "frequency": by_entity_frequency,
            "entity_docs": by_entity_docs,
        }

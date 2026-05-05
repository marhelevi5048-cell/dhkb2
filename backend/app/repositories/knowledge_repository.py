import uuid
from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.document_entity_mention import DocumentEntityMention
from app.models.knowledge_entity import KnowledgeEntity
from app.models.knowledge_relation import KnowledgeRelation


class KnowledgeRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def clear_document_results(self, document_id: uuid.UUID) -> None:
        await self.db.execute(
            delete(KnowledgeRelation).where(KnowledgeRelation.document_id == document_id)
        )
        await self.db.execute(
            delete(DocumentEntityMention).where(DocumentEntityMention.document_id == document_id)
        )
        await self.db.execute(
            delete(DocumentChunk).where(DocumentChunk.document_id == document_id)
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
        return {
            "chunks": list(chunks_result.scalars().all()),
            "mentions": list(mentions_result.scalars().all()),
            "relations": list(relations_result.scalars().all()),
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

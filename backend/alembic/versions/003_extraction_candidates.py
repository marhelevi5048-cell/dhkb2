"""extraction candidate pool

Revision ID: 003_extraction_candidates
Revises: 002_knowledge_graph
Create Date: 2026-05-16 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003_extraction_candidates"
down_revision: Union[str, None] = "002_knowledge_graph"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "extraction_candidates",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "chunk_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("document_chunks.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("candidate_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("source", sa.String(64), nullable=False, server_default="term_mining"),
        sa.Column("confidence", sa.Integer(), nullable=False, server_default="50"),
        sa.Column("entity_type", sa.String(64), nullable=True),
        sa.Column("name", sa.String(256), nullable=True),
        sa.Column("relation_type", sa.String(64), nullable=True),
        sa.Column("source_name", sa.String(256), nullable=True),
        sa.Column("source_type", sa.String(64), nullable=True),
        sa.Column("target_name", sa.String(256), nullable=True),
        sa.Column("target_type", sa.String(64), nullable=True),
        sa.Column("evidence_text", sa.Text(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("metadata", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_extraction_candidates_document_id", "extraction_candidates", ["document_id"])
    op.create_index("ix_extraction_candidates_chunk_id", "extraction_candidates", ["chunk_id"])
    op.create_index("ix_extraction_candidates_candidate_type", "extraction_candidates", ["candidate_type"])
    op.create_index("ix_extraction_candidates_status", "extraction_candidates", ["status"])
    op.create_index(
        "ix_extraction_candidates_doc_status_confidence",
        "extraction_candidates",
        ["document_id", "status", "confidence"],
    )


def downgrade() -> None:
    op.drop_index("ix_extraction_candidates_doc_status_confidence", table_name="extraction_candidates")
    op.drop_index("ix_extraction_candidates_status", table_name="extraction_candidates")
    op.drop_index("ix_extraction_candidates_candidate_type", table_name="extraction_candidates")
    op.drop_index("ix_extraction_candidates_chunk_id", table_name="extraction_candidates")
    op.drop_index("ix_extraction_candidates_document_id", table_name="extraction_candidates")
    op.drop_table("extraction_candidates")

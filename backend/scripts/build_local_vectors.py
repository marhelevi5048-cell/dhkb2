from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import select

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db.session import AsyncSessionLocal, engine
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.services.local_vector_service import local_vector_service

engine.echo = False


def chunk_vector_text(document: Document, chunk: DocumentChunk) -> str:
    values = [
        document.title or "",
        "；".join(str(author) for author in (document.authors or []) if str(author).strip()),
        "；".join(str(keyword) for keyword in (document.keywords or []) if str(keyword).strip()),
        chunk.section_title or "",
        chunk.content or "",
    ]
    return "\n".join(value for value in values if value.strip())


def should_build_sparse(backend: str) -> bool:
    return backend in {"hash", "all"}


def should_build_dense(backend: str) -> bool:
    return backend in {"dense", "all"}


async def build_vectors(
    *,
    limit: int | None,
    batch_size: int,
    dense_batch_size: int,
    force: bool,
    backend: str,
) -> None:
    if should_build_dense(backend) and not local_vector_service.dense_backend_configured():
        raise RuntimeError(
            "Dense vectors need LOCAL_EMBEDDING_BACKEND=sentence-transformers and LOCAL_EMBEDDING_MODEL=<local path or model name>."
        )

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Document, DocumentChunk)
            .join(DocumentChunk, DocumentChunk.document_id == Document.id)
            .where(Document.deleted_at.is_(None), DocumentChunk.content.is_not(None))
            .order_by(Document.created_at.asc(), DocumentChunk.chunk_index.asc())
        )
        rows = list(result.all())
        if limit is not None:
            rows = rows[:limit]

        total = len(rows)
        updated = 0
        skipped = 0
        last_reported = 0
        pending_dense: list[tuple[DocumentChunk, dict, str, str]] = []

        async def flush_dense(current_index: int) -> None:
            nonlocal last_reported, pending_dense, updated
            if not pending_dense:
                return
            vectors = local_vector_service.embed_dense_batch(
                [item[2] for item in pending_dense],
                batch_size=dense_batch_size,
            )
            for (chunk, metadata, _text, text_hash), vector in zip(pending_dense, vectors, strict=False):
                metadata[local_vector_service.DENSE_METADATA_KEY] = vector
                metadata["local_dense_vector_text_hash"] = text_hash
                chunk.metadata_ = metadata
            updated += len(pending_dense)
            pending_dense = []
            await db.commit()
            if updated - last_reported >= batch_size or current_index == total:
                print(f"[{current_index}/{total}] updated={updated}, skipped={skipped}", flush=True)
                last_reported = updated

        for index, (document, chunk) in enumerate(rows, start=1):
            text = chunk_vector_text(document, chunk)
            text_hash = local_vector_service.text_hash(text)
            metadata = dict(chunk.metadata_ or {})

            sparse_current = (
                metadata.get(local_vector_service.SPARSE_METADATA_KEY, {}).get("version")
                == local_vector_service.VERSION
                and metadata.get("local_vector_text_hash") == text_hash
            )
            dense_current = (
                metadata.get(local_vector_service.DENSE_METADATA_KEY, {}).get("version")
                == local_vector_service.dense_version()
                and metadata.get("local_dense_vector_text_hash") == text_hash
            )
            need_sparse = should_build_sparse(backend) and (force or not sparse_current)
            need_dense = should_build_dense(backend) and (force or not dense_current)
            if not need_sparse and not need_dense:
                skipped += 1
                continue

            if need_sparse:
                metadata[local_vector_service.SPARSE_METADATA_KEY] = local_vector_service.embed_sparse(text)
                metadata["local_vector_text_hash"] = text_hash

            if need_dense:
                pending_dense.append((chunk, metadata, text, text_hash))
                if len(pending_dense) >= dense_batch_size:
                    await flush_dense(index)
                continue

            chunk.metadata_ = metadata
            updated += 1

            if updated % batch_size == 0:
                await db.commit()
                print(f"[{index}/{total}] updated={updated}, skipped={skipped}", flush=True)

        await flush_dense(total)
        await db.commit()
        print(f"Done. total={total}, updated={updated}, skipped={skipped}", flush=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build local vectors for document chunks.")
    parser.add_argument("--limit", type=int, default=None, help="Only process the first N chunks.")
    parser.add_argument("--batch-size", type=int, default=300, help="Commit every N updated chunks.")
    parser.add_argument("--dense-batch-size", type=int, default=8, help="Encode this many chunks per dense model batch.")
    parser.add_argument("--force", action="store_true", help="Rebuild vectors even when hashes match.")
    parser.add_argument(
        "--backend",
        choices=["hash", "dense", "all"],
        default="hash",
        help="hash keeps the current no-dependency vectors; dense uses the configured sentence-transformers model; all writes both.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    await build_vectors(
        limit=args.limit,
        batch_size=args.batch_size,
        dense_batch_size=args.dense_batch_size,
        force=args.force,
        backend=args.backend,
    )


if __name__ == "__main__":
    asyncio.run(main())

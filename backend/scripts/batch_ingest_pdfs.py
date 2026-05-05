from __future__ import annotations

import argparse
import asyncio
import csv
import logging
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import fitz
from fastapi import HTTPException

from app.db.session import AsyncSessionLocal, engine
from app.schemas.document import DocumentUploadForm
from app.services.document_service import document_service
from app.services.metadata_extraction_service import metadata_extraction_service
from app.services.parsing_service import parsing_service


DEFAULT_INPUT_DIR = Path("/Users/coding/Desktop/数字人文PDF")
DEFAULT_LOG_DIR = Path(__file__).resolve().parents[1] / "logs"

logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
engine.echo = False


@dataclass
class LocalUploadFile:
    path: Path
    content: bytes
    content_type: str = "application/pdf"

    @property
    def filename(self) -> str:
        return self.path.name

    async def read(self) -> bytes:
        return self.content


def has_extractable_text(content: bytes) -> bool:
    try:
        with fitz.open(stream=content, filetype="pdf") as doc:
            for page in doc:
                if page.get_text("text").strip():
                    return True
    except Exception:
        return False
    return False


def join_list(values: list[str] | None) -> str | None:
    if not values:
        return None
    return ", ".join(value for value in values if value)


def build_upload_form(filename: str, content: bytes) -> tuple[DocumentUploadForm, dict[str, Any]]:
    preview = metadata_extraction_service.preview(filename, content)
    form = DocumentUploadForm(
        title=preview.get("title") or Path(filename).stem,
        document_type=preview.get("document_type") or "paper",
        language=preview.get("language") or "unknown",
        authors=join_list(preview.get("authors")),
        institutions=join_list(preview.get("institutions")),
        keywords=join_list(preview.get("keywords")),
        publication_year=None,
        source=preview.get("source"),
        description=preview.get("description"),
    )
    return form, preview


async def ingest_one(path: Path, parse_duplicates: bool) -> dict[str, Any]:
    row: dict[str, Any] = {
        "filename": path.name,
        "status": "",
        "document_id": "",
        "title": "",
        "authors": "",
        "institutions": "",
        "chunks": "",
        "entities": "",
        "relations": "",
        "message": "",
    }

    content = path.read_bytes()
    if not has_extractable_text(content):
        row["status"] = "skipped_no_text_layer"
        row["message"] = "PDF 未检测到可抽取文本层，需要 OCR 后再导入。"
        return row

    form, preview = build_upload_form(path.name, content)
    row["title"] = form.title or ""
    row["authors"] = form.authors or ""
    row["institutions"] = form.institutions or ""

    async with AsyncSessionLocal() as db:
        upload_file = LocalUploadFile(path=path, content=content)
        response = await document_service.upload_document(db, upload_file, form)
        document = response.document
        row["document_id"] = str(document.id)

        should_parse = document.status in {"uploaded", "parse_failed"}
        if response.duplicated and not parse_duplicates:
            row["status"] = "duplicate_skipped"
            row["message"] = f"重复文件，当前文献状态为 {document.status}。"
            return row

        if not should_parse:
            row["status"] = "already_processed" if response.duplicated else "uploaded_no_parse"
            row["message"] = f"当前文献状态为 {document.status}，无需触发解析。"
            return row

        task = await parsing_service.trigger_parse(db, document.id)
        result = task.result or {}
        row["chunks"] = result.get("chunks", "")
        row["entities"] = result.get("mentions", "")
        row["relations"] = result.get("relations", "")
        row["status"] = "parsed_duplicate" if response.duplicated else "uploaded_and_parsed"
        row["message"] = task.message or "解析完成。"
        row["title"] = document.title
        row["authors"] = join_list([str(author) for author in document.authors]) or ""
        row["institutions"] = join_list([str(item) for item in document.institutions]) or ""
        return row


async def run_batch(
    input_dir: Path,
    glob_pattern: str,
    limit: int | None,
    parse_duplicates: bool,
) -> tuple[Path, list[dict[str, Any]]]:
    files = sorted(input_dir.glob(glob_pattern))
    if limit is not None:
        files = files[:limit]

    DEFAULT_LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = DEFAULT_LOG_DIR / f"batch_ingest_{timestamp}.csv"
    rows: list[dict[str, Any]] = []

    print(f"Found {len(files)} PDF files in {input_dir}")
    for index, path in enumerate(files, start=1):
        print(f"[{index}/{len(files)}] {path.name}", flush=True)
        try:
            row = await ingest_one(path, parse_duplicates=parse_duplicates)
        except HTTPException as exc:
            row = {
                "filename": path.name,
                "status": "failed",
                "document_id": "",
                "title": "",
                "authors": "",
                "institutions": "",
                "chunks": "",
                "entities": "",
                "relations": "",
                "message": str(exc.detail),
            }
        except Exception as exc:
            row = {
                "filename": path.name,
                "status": "failed",
                "document_id": "",
                "title": "",
                "authors": "",
                "institutions": "",
                "chunks": "",
                "entities": "",
                "relations": "",
                "message": str(exc),
            }
        rows.append(row)
        print(f"    -> {row['status']}: {row['message']}", flush=True)

    fieldnames = [
        "filename",
        "status",
        "document_id",
        "title",
        "authors",
        "institutions",
        "chunks",
        "entities",
        "relations",
        "message",
    ]
    with log_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    return log_path, rows


def print_summary(log_path: Path, rows: list[dict[str, Any]]) -> None:
    counts: dict[str, int] = {}
    for row in rows:
        status = row["status"]
        counts[status] = counts.get(status, 0) + 1

    print("\nSummary")
    for status, count in sorted(counts.items()):
        print(f"  {status}: {count}")
    print(f"Log: {log_path}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Batch ingest PDFs into the DH knowledge base.")
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT_DIR)
    parser.add_argument("--glob", default="*.pdf", help="Glob pattern relative to input-dir.")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--parse-duplicates",
        action="store_true",
        help="If a file already exists but is still uploaded/parse_failed, trigger parsing for it.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    log_path, rows = await run_batch(
        input_dir=args.input_dir,
        glob_pattern=args.glob,
        limit=args.limit,
        parse_duplicates=args.parse_duplicates,
    )
    print_summary(log_path, rows)


if __name__ == "__main__":
    asyncio.run(main())

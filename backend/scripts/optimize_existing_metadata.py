from __future__ import annotations

import argparse
import asyncio
import csv
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import selectinload

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.db.session import AsyncSessionLocal, engine
from app.models.document import Document
from app.services.metadata_extraction_service import metadata_extraction_service
from app.services.minio_service import minio_service

engine.echo = False

LOG_DIR = ROOT / "logs"


def normalize(value: object) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", "", str(value)).replace("：", ":").strip().lower()


def clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def list_text(values: list[Any] | None) -> str:
    if not values:
        return ""
    return "；".join(clean_text(value) for value in values if clean_text(value))


def filename_title(filename: str) -> str:
    stem = Path(filename).stem
    if "_" in stem:
        stem = stem.rsplit("_", 1)[0]
    stem = stem.replace("_", " ")
    stem = re.sub(r"\s+", " ", stem).strip()
    title = metadata_extraction_service._clean_title(stem)  # noqa: SLF001
    return title or ""


def title_score(title: str) -> int:
    title = clean_text(title)
    if not title:
        return -100
    normalized = unicodedata.normalize("NFKC", title)
    if metadata_extraction_service._is_bad_title_line(normalized):  # noqa: SLF001
        return -40

    score = 0
    length = len(normalized)
    if 8 <= length <= 90:
        score += 18
    elif length < 8:
        score -= 12
    elif length > 130:
        score -= 18

    if re.search(r"[\u4e00-\u9fff]", normalized):
        score += 8
    if re.search(r"(研究|分析|方法|系统|平台|知识|数字人文|模型|工具|可视化|构建|应用|路径|实践|启示|设计)", normalized, re.I):
        score += 18
    if "——" in normalized or "：" in normalized or "《" in normalized:
        score += 8
    if re.search(r"(University|College|Institute|School)$", normalized, re.I):
        score -= 25
    if re.search(r"(硕士学位论文|博士学位论文|网络首发论文|研究论文|JIANGSU UNIVERSITY)", normalized, re.I):
        score -= 30
    return score


def best_title(old_title: str, preview_title: str, filename: str) -> tuple[str, str, int, int]:
    stem_title = filename_title(filename)
    candidates = [
        ("preview", preview_title or ""),
        ("filename", stem_title),
    ]
    source, candidate = max(candidates, key=lambda item: title_score(item[1]))
    old_score = title_score(old_title)
    new_score = title_score(candidate)
    return candidate, source, old_score, new_score


def should_update_title(old_title: str, new_title: str, old_score: int, new_score: int) -> bool:
    if not new_title or normalize(old_title) == normalize(new_title):
        return False
    old_norm = normalize(old_title)
    new_norm = normalize(new_title)
    if not old_title:
        return new_score >= 12
    if old_score < 0 and new_score >= 12:
        return True
    if old_norm and old_norm in new_norm and len(new_title) >= len(old_title) + 8 and new_score >= old_score:
        return True
    if new_score - old_score >= 20 and new_score >= 18:
        return True
    return False


def bad_author(value: str) -> bool:
    return metadata_extraction_service._is_bad_author_name(value)  # noqa: SLF001


def should_update_authors(old: list[Any] | None, new: list[str]) -> bool:
    old_values = [clean_text(value) for value in (old or []) if clean_text(value)]
    new_values = [clean_text(value) for value in new if clean_text(value)]
    if not new_values or [normalize(v) for v in old_values] == [normalize(v) for v in new_values]:
        return False
    if not old_values:
        return True
    if any(bad_author(value) for value in old_values):
        return True
    if len(new_values) >= len(old_values) and normalize(new_values[0]) == normalize(old_values[0]):
        return True
    return False


def institution_is_noisy(value: str) -> bool:
    value = clean_text(value)
    if not value:
        return True
    if len(value) > 35 and re.search(r"(是|能够|可以|研究|本文|项目|对|的)", value):
        return True
    if re.search(r"(隶属于|高等教育数字化转型|无法到|能够与)", value):
        return True
    return False


def should_update_institutions(old: list[Any] | None, new: list[str]) -> bool:
    old_values = [clean_text(value) for value in (old or []) if clean_text(value)]
    new_values = [clean_text(value) for value in new if clean_text(value)]
    if not new_values or [normalize(v) for v in old_values] == [normalize(v) for v in new_values]:
        return False
    if not old_values:
        return True
    if any(institution_is_noisy(value) for value in old_values):
        return True
    return False


def should_update_keywords(old: list[Any] | None, new: list[str]) -> bool:
    old_values = [clean_text(value) for value in (old or []) if clean_text(value)]
    new_values = [clean_text(value) for value in new if 1 < len(clean_text(value)) <= 40]
    if not new_values or [normalize(v) for v in old_values] == [normalize(v) for v in new_values]:
        return False
    if not old_values:
        return True
    if len(old_values) == 1 and len(old_values[0]) > 30 and len(new_values) > 1:
        return True
    return False


def pick_updates(
    doc: Document,
    preview: dict,
    *,
    include_keywords: bool = False,
    include_year: bool = False,
) -> tuple[dict[str, Any], dict[str, str]]:
    updates: dict[str, Any] = {}
    reasons: dict[str, str] = {}

    new_title, title_source, old_score, new_score = best_title(
        old_title=doc.title,
        preview_title=preview.get("title") or "",
        filename=doc.original_filename,
    )
    if should_update_title(doc.title, new_title, old_score, new_score):
        updates["title"] = new_title
        reasons["title"] = f"{title_source}: old_score={old_score}, new_score={new_score}"

    if should_update_authors(doc.authors, preview.get("authors") or []):
        updates["authors"] = preview["authors"][:8]
        reasons["authors"] = "new authors are safer or old authors look noisy"

    if should_update_institutions(doc.institutions, preview.get("institutions") or []):
        updates["institutions"] = preview["institutions"][:2]
        reasons["institutions"] = "replace empty/noisy institutions with main institutions"

    if include_keywords and should_update_keywords(doc.keywords, preview.get("keywords") or []):
        updates["keywords"] = preview["keywords"][:12]
        reasons["keywords"] = "replace empty/noisy keywords"

    new_document_type = preview.get("document_type")
    if (
        doc.document_type in {"other", "", None}
        and new_document_type
        and new_document_type != "other"
        and new_document_type != doc.document_type
    ):
        updates["document_type"] = preview["document_type"]
        reasons["document_type"] = "fill missing document type"

    if doc.language in {"unknown", "", None} and preview.get("language") not in {None, "unknown"}:
        updates["language"] = preview["language"]
        reasons["language"] = "fill missing language"

    if include_year and doc.publication_year is None and preview.get("publication_year"):
        updates["publication_year"] = preview["publication_year"]
        reasons["publication_year"] = "fill only explicit year"

    if not doc.source and preview.get("source"):
        updates["source"] = preview["source"]
        reasons["source"] = "fill only explicit source"

    return updates, reasons


async def optimize(
    limit: int | None,
    apply: bool,
    include_keywords: bool = False,
    include_year: bool = False,
) -> Path:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = LOG_DIR / f"metadata_optimize_{timestamp}.csv"

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Document)
            .options(selectinload(Document.file_object))
            .where(Document.deleted_at.is_(None), Document.file_id.is_not(None))
            .order_by(Document.created_at.asc())
        )
        docs = list(result.scalars().all())
        if limit is not None:
            docs = docs[:limit]

        rows: list[dict[str, Any]] = []
        changed = 0
        failed = 0

        for index, doc in enumerate(docs, start=1):
            print(f"[{index}/{len(docs)}] {doc.original_filename}", flush=True)
            row: dict[str, Any] = {
                "document_id": str(doc.id),
                "filename": doc.original_filename,
                "status": "unchanged",
                "fields": "",
                "old_title": doc.title,
                "new_title": "",
                "old_authors": list_text(doc.authors),
                "new_authors": "",
                "old_institutions": list_text(doc.institutions),
                "new_institutions": "",
                "old_keywords": list_text(doc.keywords),
                "new_keywords": "",
                "old_document_type": doc.document_type or "",
                "new_document_type": "",
                "old_language": doc.language or "",
                "new_language": "",
                "old_publication_year": doc.publication_year or "",
                "new_publication_year": "",
                "old_source": doc.source or "",
                "new_source": "",
                "reasons": "",
                "message": "",
            }
            try:
                if not doc.file_object:
                    row["status"] = "skipped"
                    row["message"] = "missing file object"
                    rows.append(row)
                    continue
                content = await minio_service.get_object_bytes(doc.file_object.object_name)
                preview = metadata_extraction_service.preview(doc.original_filename, content)
                updates, reasons = pick_updates(
                    doc,
                    preview,
                    include_keywords=include_keywords,
                    include_year=include_year,
                )
                if updates:
                    row["status"] = "updated" if apply else "would_update"
                    row["fields"] = "；".join(updates.keys())
                    row["new_title"] = updates.get("title", doc.title)
                    row["new_authors"] = list_text(updates.get("authors", doc.authors))
                    row["new_institutions"] = list_text(updates.get("institutions", doc.institutions))
                    row["new_keywords"] = list_text(updates.get("keywords", doc.keywords))
                    row["new_document_type"] = updates.get("document_type", doc.document_type) or ""
                    row["new_language"] = updates.get("language", doc.language) or ""
                    row["new_publication_year"] = updates.get("publication_year", doc.publication_year) or ""
                    row["new_source"] = updates.get("source", doc.source) or ""
                    row["reasons"] = "；".join(f"{field}: {reason}" for field, reason in reasons.items())
                    changed += 1
                    if apply:
                        for field, value in updates.items():
                            setattr(doc, field, value)
                        doc.updated_at = datetime.now(timezone.utc)
                        await db.flush()
                else:
                    row["new_title"] = doc.title
                    row["new_authors"] = list_text(doc.authors)
                    row["new_institutions"] = list_text(doc.institutions)
                    row["new_keywords"] = list_text(doc.keywords)
                    row["new_document_type"] = doc.document_type or ""
                    row["new_language"] = doc.language or ""
                    row["new_publication_year"] = doc.publication_year or ""
                    row["new_source"] = doc.source or ""
                rows.append(row)
            except Exception as exc:
                failed += 1
                row["status"] = "failed"
                row["message"] = str(exc)
                rows.append(row)
                print(f"    -> failed: {exc}", flush=True)

        if apply:
            await db.commit()

    with report_path.open("w", newline="", encoding="utf-8-sig") as file:
        fieldnames = [
            "document_id",
            "filename",
            "status",
            "fields",
            "old_title",
            "new_title",
            "old_authors",
            "new_authors",
            "old_institutions",
            "new_institutions",
            "old_keywords",
            "new_keywords",
            "old_document_type",
            "new_document_type",
            "old_language",
            "new_language",
            "old_publication_year",
            "new_publication_year",
            "old_source",
            "new_source",
            "reasons",
            "message",
        ]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Report: {report_path}")
    print(f"Documents: {len(rows)}, changed={changed}, failed={failed}, apply={apply}")
    return report_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Safely improve metadata for existing documents.")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--apply", action="store_true", help="Write high-confidence changes to the database.")
    parser.add_argument(
        "--include-keywords",
        action="store_true",
        help="Also fill missing keywords. Off by default because inferred graph labels are not always good metadata keywords.",
    )
    parser.add_argument(
        "--include-year",
        action="store_true",
        help="Also fill missing publication_year values. Off by default because year extraction needs separate review.",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    await optimize(
        limit=args.limit,
        apply=args.apply,
        include_keywords=args.include_keywords,
        include_year=args.include_year,
    )


if __name__ == "__main__":
    asyncio.run(main())

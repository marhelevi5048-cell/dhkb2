from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.schemas.common import PageResult
from app.schemas.document import (
    DocumentRead,
    MetadataQualityIssue,
    MetadataQualityItem,
    MetadataQualitySummary,
)
from app.services.metadata_extraction_service import metadata_extraction_service


SEVERITY_SCORE = {"low": 1, "medium": 2, "high": 3}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
GENERIC_KEYWORDS = {
    "人物",
    "机构",
    "事件",
    "地点",
    "时间",
    "作品",
    "数据",
    "方法",
    "工具",
}


def clean_text(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split()).strip()


def clean_list(values: list[Any] | None) -> list[str]:
    return [clean_text(value) for value in (values or []) if clean_text(value)]


def normalize(value: object) -> str:
    return re.sub(r"\s+", "", clean_text(value)).replace("：", ":").lower()


def filename_title(filename: str) -> str:
    stem = Path(filename).stem.strip()
    if "_" in stem:
        stem = stem.rsplit("_", 1)[0]
    stem = stem.replace("_", " ")
    stem = re.sub(r"\s+", " ", stem).strip()
    return metadata_extraction_service._clean_title(stem) or ""  # noqa: SLF001


def filename_authors(filename: str) -> list[str]:
    stem = Path(filename).stem.strip()
    if "_" not in stem:
        return []
    suffix = stem.rsplit("_", 1)[1].strip("_ ")
    suffix = suffix.replace("，", ",").replace("、", ",").replace("；", ",")
    parts = [part.strip() for part in suffix.split(",") if part.strip()]
    candidates: list[str] = []
    for part in parts:
        if metadata_extraction_service._is_bad_author_name(part):  # noqa: SLF001
            continue
        if re.fullmatch(r"[\u4e00-\u9fff·]{2,8}", part) or re.fullmatch(r"[A-Za-z][A-Za-z .'-]{2,40}", part):
            candidates.append(part)
    return candidates[:8]


def title_score(title: str) -> int:
    title = clean_text(title)
    if not title:
        return -100
    if metadata_extraction_service._is_bad_title_line(title):  # noqa: SLF001
        return -50

    score = 0
    length = len(title)
    if 8 <= length <= 90:
        score += 20
    elif length < 8:
        score -= 16
    elif length > 130:
        score -= 20

    if re.search(r"[\u4e00-\u9fff]", title):
        score += 8
    if re.search(r"(研究|分析|方法|系统|平台|知识|数字人文|模型|工具|可视化|构建|应用|路径|实践|启示|设计)", title, re.I):
        score += 18
    if "——" in title or "：" in title or "《" in title:
        score += 8
    if re.search(r"(网络首发论文|研究论文|硕士学位论文|博士学位论文|UDC|JIANGSU UNIVERSITY)", title, re.I):
        score -= 30
    if len(title) > 110 and re.search(r"(本文|利用|基础上|关键词|摘要|目的|方法|结果|结论)", title):
        score -= 24
    return score


def add_issue(
    issues: list[MetadataQualityIssue],
    field: str,
    severity: str,
    message: str,
    current_value: Any,
    suggested_value: Any = None,
    can_auto_fix: bool = False,
) -> None:
    issues.append(
        MetadataQualityIssue(
            field=field,
            severity=severity,
            message=message,
            current_value=current_value,
            suggested_value=suggested_value,
            can_auto_fix=can_auto_fix,
        )
    )


class MetadataQualityService:
    async def list_quality(
        self,
        db: AsyncSession,
        *,
        page: int = 1,
        page_size: int = 20,
        severity: str | None = None,
        field: str | None = None,
        keyword: str | None = None,
        include_clean: bool = False,
    ) -> PageResult[MetadataQualityItem]:
        items = await self._all_quality_items(db)
        items = self._filter_items(items, severity=severity, field=field, keyword=keyword, include_clean=include_clean)
        total = len(items)
        start = (page - 1) * page_size
        end = start + page_size
        return PageResult(items=items[start:end], total=total, page=page, page_size=page_size)

    async def summary(self, db: AsyncSession) -> MetadataQualitySummary:
        items = await self._all_quality_items(db)
        high = medium = low = 0
        by_field: dict[str, int] = {}
        for item in items:
            if not item.issues:
                continue
            if item.max_severity == "high":
                high += 1
            elif item.max_severity == "medium":
                medium += 1
            else:
                low += 1
            for issue in item.issues:
                by_field[issue.field] = by_field.get(issue.field, 0) + 1

        issue_documents = high + medium + low
        return MetadataQualitySummary(
            total_documents=len(items),
            issue_documents=issue_documents,
            clean_documents=len(items) - issue_documents,
            high=high,
            medium=medium,
            low=low,
            by_field=by_field,
        )

    async def _all_quality_items(self, db: AsyncSession) -> list[MetadataQualityItem]:
        result = await db.execute(
            select(Document)
            .where(Document.deleted_at.is_(None))
            .order_by(Document.updated_at.desc(), Document.created_at.desc())
        )
        docs = list(result.scalars().all())
        items = [self.inspect_document(doc) for doc in docs]
        items.sort(key=lambda item: (SEVERITY_ORDER.get(item.max_severity, 3), -item.score, item.document.title))
        return items

    def _filter_items(
        self,
        items: list[MetadataQualityItem],
        *,
        severity: str | None,
        field: str | None,
        keyword: str | None,
        include_clean: bool,
    ) -> list[MetadataQualityItem]:
        filtered: list[MetadataQualityItem] = []
        keyword_norm = normalize(keyword)
        for item in items:
            if not include_clean and not item.issues:
                continue
            if severity and item.max_severity != severity:
                continue
            if field and not any(issue.field == field for issue in item.issues):
                continue
            if keyword_norm:
                haystack = normalize(
                    " ".join(
                        [
                            item.document.title,
                            item.document.original_filename,
                            " ".join(str(author) for author in item.document.authors),
                            " ".join(str(inst) for inst in item.document.institutions),
                        ]
                    )
                )
                if keyword_norm not in haystack:
                    continue
            filtered.append(item)
        return filtered

    def inspect_document(self, doc: Document) -> MetadataQualityItem:
        issues: list[MetadataQualityIssue] = []
        title = clean_text(doc.title)
        file_title = filename_title(doc.original_filename)
        file_authors = filename_authors(doc.original_filename)
        authors = clean_list(doc.authors)
        institutions = clean_list(doc.institutions)
        keywords = clean_list(doc.keywords)

        self._inspect_title(issues, title, file_title)
        self._inspect_authors(issues, authors, file_authors)
        self._inspect_institutions(issues, institutions)
        self._inspect_keywords(issues, keywords)
        self._inspect_year(issues, doc.publication_year)
        self._inspect_language(issues, doc.language)

        if not issues:
            max_severity = "clean"
            score = 0
        else:
            max_severity = max(issues, key=lambda issue: SEVERITY_SCORE.get(issue.severity, 0)).severity
            score = sum(SEVERITY_SCORE.get(issue.severity, 0) for issue in issues)

        return MetadataQualityItem(
            document=DocumentRead.model_validate(doc),
            issue_count=len(issues),
            max_severity=max_severity,
            score=score,
            issues=issues,
        )

    def _inspect_title(self, issues: list[MetadataQualityIssue], title: str, file_title: str) -> None:
        current_score = title_score(title)
        file_score = title_score(file_title)
        if not title:
            add_issue(issues, "title", "high", "标题为空，会影响检索、引用和推荐依据。", title, file_title or None, bool(file_title))
            return
        if current_score < 0 and file_score >= 12:
            add_issue(issues, "title", "high", "当前标题像页眉、学校名、摘要片段或格式信息。", title, file_title, True)
            return
        if normalize(title) in normalize(file_title) and len(file_title) >= len(title) + 8 and file_score >= current_score:
            add_issue(issues, "title", "medium", "标题可能缺少副标题或研究对象，建议补全。", title, file_title, True)
            return
        if file_score - current_score >= 24 and file_score >= 20:
            add_issue(issues, "title", "medium", "文件名中的标题比当前标题更像完整论文题名。", title, file_title, True)

    def _inspect_authors(self, issues: list[MetadataQualityIssue], authors: list[str], file_authors: list[str]) -> None:
        if not authors and file_authors:
            add_issue(issues, "authors", "medium", "作者为空，但文件名里看起来包含作者。", authors, file_authors, True)
            return
        noisy = [
            author
            for author in authors
            if metadata_extraction_service._is_bad_author_name(author)  # noqa: SLF001
            or len(author) > 16
            or re.search(r"(学院|大学|研究|摘要|关键词|本文|机构|单位|历史地理|信息化|兴起)", author)
        ]
        if noisy:
            add_issue(
                issues,
                "authors",
                "high",
                "作者字段里出现了机构名、摘要词句或明显不是人名的内容。",
                authors,
                file_authors or None,
                bool(file_authors),
            )

    def _inspect_institutions(self, issues: list[MetadataQualityIssue], institutions: list[str]) -> None:
        noisy = [
            inst
            for inst in institutions
            if len(inst) > 40 and re.search(r"(本文|研究|可以|能够|通过|问题|方法|目标|需求)", inst)
        ]
        if noisy:
            add_issue(issues, "institutions", "high", "机构字段像正文句子，不像作者单位。", institutions, institutions[:2], True)
            return
        if len(institutions) > 2:
            add_issue(issues, "institutions", "low", "机构较多；系统展示和推荐时通常只需要主要两个机构。", institutions, institutions[:2], True)

    def _inspect_keywords(self, issues: list[MetadataQualityIssue], keywords: list[str]) -> None:
        if not keywords:
            add_issue(issues, "keywords", "low", "关键词为空。推荐仍可依赖正文图谱，但元数据检索会弱一些。", keywords)
            return

        generic = [keyword for keyword in keywords if keyword in GENERIC_KEYWORDS]
        long_keywords = [keyword for keyword in keywords if len(keyword) > 40 or re.search(r"[。；;]", keyword)]
        if len(generic) == len(keywords):
            add_issue(issues, "keywords", "medium", "关键词像知识图谱实体类型，不像论文原始关键词。", keywords)
        elif long_keywords:
            add_issue(issues, "keywords", "medium", "关键词里包含过长短语或句子，可能是摘要内容误入。", keywords)

    def _inspect_year(self, issues: list[MetadataQualityIssue], year: int | None) -> None:
        if year is None:
            return
        current_year = datetime.now().year
        if year < 1900 or year > current_year + 1:
            add_issue(issues, "publication_year", "high", "年份超出合理范围，建议人工核对。", year)

    def _inspect_language(self, issues: list[MetadataQualityIssue], language: str) -> None:
        if language in {"", "unknown", None}:
            add_issue(issues, "language", "low", "语言未知。一般不影响推荐，但会影响筛选统计。", language)


metadata_quality_service = MetadataQualityService()

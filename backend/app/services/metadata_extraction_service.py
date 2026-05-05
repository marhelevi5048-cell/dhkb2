from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import fitz
from docx import Document as DocxDocument

from app.services.knowledge_lexicon import iter_terms


class MetadataExtractionService:
    def preview(self, filename: str, content: bytes) -> dict:
        extension = Path(filename).suffix.lower().lstrip(".")
        warnings: list[str] = []
        metadata: dict = {}
        text = ""

        try:
            if extension == "pdf":
                metadata, text = self._from_pdf(content)
            elif extension == "docx":
                metadata, text = self._from_docx(content)
            elif extension in {"txt", "md"}:
                text = content.decode("utf-8-sig", errors="ignore")[:8000]
            else:
                warnings.append(f"暂不支持从 .{extension} 自动识别元数据，已使用文件名推断。")
        except Exception as exc:
            warnings.append(f"自动识别元数据失败，已使用文件名推断: {exc}")

        stem = self._clean_stem(filename)
        title = self._best_title(metadata, text, stem)
        metadata_authors = self._split_people(metadata.get("author") or metadata.get("authors"))
        keywords = self._split_keywords(metadata.get("keywords") or metadata.get("subject"))
        text_authors = self._authors_from_text(text, title)
        filename_authors = self._authors_from_filename(filename)
        text_keywords = self._keywords_from_text(text)
        if filename_authors and text_authors and not self._same_author_prefix(text_authors, filename_authors):
            authors = filename_authors
        else:
            authors = text_authors or filename_authors or metadata_authors
        if text_keywords:
            keywords = text_keywords
        if not keywords:
            keywords = self._keywords_from_lexicon(text)

        document_type = self._document_type(filename, text)
        language = self._language(f"{title}\n{text[:3000]}")
        institutions = self._institutions(text, authors)
        publication_year = self._publication_year(metadata, text)
        source = self._source_from_text(text)

        confidence = "medium" if (metadata or text) else "low"
        if title and (authors or keywords):
            confidence = "high"

        return {
            "title": title,
            "document_type": document_type,
            "language": language,
            "authors": authors[:8],
            "institutions": institutions[:2],
            "keywords": keywords[:12],
            "publication_year": publication_year,
            "source": source,
            "description": None,
            "confidence": confidence,
            "warnings": warnings,
        }

    def _from_pdf(self, content: bytes) -> tuple[dict, str]:
        with fitz.open(stream=content, filetype="pdf") as doc:
            metadata = dict(doc.metadata or {})
            parts: list[str] = []
            if doc.page_count:
                visual_title = self._visual_title_from_pdf_page(doc[0])
                if visual_title:
                    metadata["visual_title"] = visual_title
            for page in list(doc)[:3]:
                page_text = page.get_text("text").strip()
                if page_text:
                    parts.append(page_text)
            return metadata, "\n".join(parts)[:8000]

    def _from_docx(self, content: bytes) -> tuple[dict, str]:
        from io import BytesIO

        doc = DocxDocument(BytesIO(content))
        props = doc.core_properties
        metadata = {
            "title": props.title,
            "author": props.author,
            "keywords": props.keywords,
            "subject": props.subject,
            "created": props.created.isoformat() if props.created else None,
            "modified": props.modified.isoformat() if props.modified else None,
        }
        parts = [p.text.strip() for p in doc.paragraphs[:80] if p.text.strip()]
        return metadata, "\n".join(parts)[:8000]

    def _clean_stem(self, filename: str) -> str:
        stem = Path(filename).stem
        stem = re.sub(r"[_\-]+", " ", stem)
        stem = re.sub(r"\s+", " ", stem).strip()
        return stem or filename

    def _clean_title(self, value: object) -> str | None:
        if not value:
            return None
        title = str(value).strip()
        title = unicodedata.normalize("NFKC", title)
        title = re.sub(r"^(Microsoft Word|WPS文字|PDFCreator)\s*[-_]\s*", "", title, flags=re.I)
        title = re.sub(r"\.(docx?|pdf|txt|md)$", "", title, flags=re.I)
        title = re.sub(r"[_]+", " ", title)
        title = re.sub(r"\s+", " ", title).strip(" -_")
        title = self._normalize_title_spacing(title)
        if not title or title.lower() in {"untitled", "unknown", "document", "new document"}:
            return None
        if self._is_bad_title_line(title):
            return None
        return title

    def _title_from_text(self, text: str) -> str | None:
        candidates: list[tuple[int, str]] = []
        for index, line in enumerate(text.splitlines()[:40]):
            title = self._clean_title(line)
            if not title:
                continue
            score = 80 - index
            if 10 <= len(title) <= 80:
                score += 10
            if re.search(r"[\u4e00-\u9fff]", title):
                score += 6
            if re.search(r"(研究|分析|方法|系统|平台|知识|数字人文|模型|工具|可视化)", title, re.I):
                score += 8
            candidates.append((score, title))
        if not candidates:
            return None
        return sorted(candidates, key=lambda item: item[0], reverse=True)[0][1]

    def _best_title(self, metadata: dict, text: str, stem: str) -> str:
        candidates = [
            self._clean_title(metadata.get("visual_title")),
            self._clean_title(metadata.get("title")),
            self._title_from_text(text),
            self._clean_title(stem),
        ]
        for candidate in candidates:
            if candidate:
                return candidate
        return stem

    def _visual_title_from_pdf_page(self, page) -> str | None:
        page_dict = page.get_text("dict")
        rows: list[tuple[float, float, float, str]] = []
        for block in page_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                line_text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
                if not line_text:
                    continue
                if self._looks_like_author_name_line(line_text):
                    continue
                sizes = [float(span.get("size", 0)) for span in line.get("spans", []) if span.get("text", "").strip()]
                if not sizes:
                    continue
                y0 = min(float(span.get("bbox", [0, 0, 0, 0])[1]) for span in line.get("spans", []))
                x0 = min(float(span.get("bbox", [0, 0, 0, 0])[0]) for span in line.get("spans", []))
                title = self._clean_title(line_text)
                if title and y0 < page.rect.height * 0.62:
                    rows.append((y0, x0, max(sizes), title))

        if not rows:
            return None

        rows.sort(key=lambda item: item[0])
        groups: list[list[tuple[float, float, float, str]]] = []
        for row in rows:
            if not groups:
                groups.append([row])
                continue
            prev = groups[-1][-1]
            same_title_block = abs(row[2] - prev[2]) <= 1.2 and row[0] - prev[0] <= 45
            subtitle_line = self._is_subtitle_line(row[3]) and row[0] - prev[0] <= 45
            mixed_translation = self._is_chinese_text(prev[3]) and self._is_english_text(row[3])
            if (same_title_block or subtitle_line) and not mixed_translation and len(groups[-1]) < 3:
                groups[-1].append(row)
            else:
                groups.append([row])

        best: tuple[float, str] | None = None
        for group in groups:
            lines = [item[3] for item in group]
            title = self._clean_title(self._join_title_lines(lines))
            if not title:
                continue
            avg_size = sum(item[2] for item in group) / len(group)
            first_y = group[0][0]
            score = avg_size * 3 - first_y / 25
            if re.search(r"[《“].+[》”]", title):
                score += 35
            if "——" in title:
                score += 18
            if re.search(r"(研究|分析|挖掘|可视化|方法|系统|平台|模型|数字人文|GIS|Content|Mining|Visualization)", title, re.I):
                score += 20
            if re.search(r"[\u4e00-\u9fff]", title):
                score += 8
            if len(title) < 8:
                score -= 20
            if best is None or score > best[0]:
                best = (score, title)
        return best[1] if best else None

    def _looks_like_author_name_line(self, value: str) -> bool:
        compact = re.sub(r"[\s　]+", "", value.strip())
        if compact in {"研究", "探索", "分析", "应用"}:
            return False
        if re.search(r"(研究|分析|挖掘|可视化|方法|系统|平台|模型|数字人文|数据库|信息化|服务|方案|项目)", compact):
            return False
        return bool(re.fullmatch(r"[\u4e00-\u9fff·]{2,10}", compact))

    def _is_subtitle_line(self, value: str) -> bool:
        return bool(re.match(r"^[—\-―-]{2,}|^[-－]+", value.strip()))

    def _is_chinese_text(self, value: str) -> bool:
        return bool(re.search(r"[\u4e00-\u9fff]", value))

    def _is_english_text(self, value: str) -> bool:
        letters = len(re.findall(r"[A-Za-z]", value))
        zh = len(re.findall(r"[\u4e00-\u9fff]", value))
        return letters >= 8 and zh == 0

    def _join_title_lines(self, lines: list[str]) -> str:
        result = ""
        for line in lines:
            line = line.strip()
            if not line:
                continue
            if not result:
                result = line
                continue
            if self._is_subtitle_line(line):
                result += line
                continue
            if re.search(r"[\u4e00-\u9fff]$", result) and re.search(r"^[\u4e00-\u9fff]", line):
                result += line
            else:
                result += " " + line
        return result

    def _normalize_title_spacing(self, title: str) -> str:
        title = title.replace(":", "：")
        title = re.sub(r"[—―-]{2,}", "——", title)
        title = re.sub(r"\s*——\s*", "——", title)
        title = re.sub(r"\s*：\s*", "：", title)
        title = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", title)
        title = re.sub(r"(?<=[A-Za-z0-9])\s+(?=[\u4e00-\u9fff])", "", title)
        title = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[A-Za-z0-9])", "", title)
        title = re.sub(r"(?<=[“《])\s+", "", title)
        title = re.sub(r"\s+(?=[”》])", "", title)
        title = re.sub(r"(?<=[“”])\s+(?=[：:])", "", title)
        title = re.sub(r"\s+", " ", title)
        return title.strip()

    def _is_bad_title_line(self, title: str) -> bool:
        value = title.strip()
        if len(value) < 4 and value not in {"研究", "探索", "分析", "应用"}:
            return True
        if len(value) > 160:
            return True
        label_pattern = (
            r"^(摘要|关键词|关键字|作者|作者简介|基金项目|参考文献|"
            r"abstract|keywords?|authors?|references?|doi)\b"
        )
        if re.match(label_pattern, value, re.I):
            return True
        if re.fullmatch(r"[\d\s\-_.:/年月日第卷期页]+", value):
            return True
        if re.match(r"^\d+\s*[·•]\s*[\u4e00-\u9fffA-Za-z ]+\s*[·•]?$", value):
            return True
        if re.search(r"(图书馆杂志|Library Journal|DIGITAL HUMANITIES|SHANXI ARCHIVES|总第\d+期|第\d+期)", value, re.I):
            return True
        if re.search(r"(第\s*\d+\s*卷|第\s*\d+\s*期|Vol\.?\s*\d+|No\.?\s*\d+|ISSN|CN\s*\d+)", value, re.I):
            return True
        if re.search(r"(博士学位论文|硕士学位论文|学位论文|学术学位|专业学位|单位代码|分类号|密级|研究生学号|培养单位|指导教师|研究方向|专业[:：])", value):
            return True
        if re.search(r"(大学|学院|研究院|研究所|中心|实验室)$", value) and len(value) < 30:
            return True
        if re.fullmatch(r"[A-Z&.\- ]{4,80}(UNIVERSITY|COLLEGE|INSTITUTE|SCHOOL|DEPARTMENT)", value):
            return True
        if re.fullmatch(r"(JIANGSU|NANJING|PEKING|TSINGHUA|FUDAN|ZHEJIANG|WUHAN|SICHUAN|SUN YAT-SEN) UNIVERSITY", value, re.I):
            return True
        simplified = re.sub(
            r"\b(final|draft|revised|revision|version|v\d+|copy|paper|document|doc|论文|终稿|定稿|修改稿)\b",
            "",
            value.lower(),
        )
        simplified = re.sub(r"[\d\s\-_.()（）]+", "", simplified)
        if not simplified:
            return True
        if len(re.findall(r"[，,；;。.!?？]", value)) >= 4:
            return True
        return False

    def _split_people(self, value: object) -> list[str]:
        if not value:
            return []
        raw = str(value).strip()
        raw = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", " ", raw)
        raw = re.sub(r"\b(orcid|corresponding author|通讯作者|通信作者)\b.*", " ", raw, flags=re.I)
        raw = re.sub(r"^(作者|authors?)\s*[:：]\s*", "", raw, flags=re.I)
        raw = self._remove_affiliation_brackets(raw)
        raw = re.sub(r"[\*†‡§#■◆●•]+", " ", raw)
        raw = re.sub(r"(?<=[\u4e00-\u9fffA-Za-z])[\d¹²³⁴⁵⁶⁷⁸⁹⁰]+", "", raw)
        raw = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", raw)
        raw = re.sub(r"\band\b", ",", raw, flags=re.I)

        parts = re.split(r"[,;，；、/\n]+", raw)
        if len(parts) == 1:
            parts = re.split(r"\s{1,}", raw)

        authors: list[str] = []
        for part in parts:
            for name in self._extract_names_from_part(part):
                if name not in authors:
                    authors.append(name)
        return authors

    def _split_keywords(self, value: object) -> list[str]:
        if not value:
            return []
        raw = str(value).strip()
        parts = re.split(r"[,;，；、\n]+", raw)
        return [p.strip() for p in parts if 1 < len(p.strip()) <= 40]

    def _authors_from_text(self, text: str, title: str | None = None) -> list[str]:
        lines = [line.strip() for line in text.splitlines()[:80] if line.strip()]
        for line in lines[:40]:
            match = re.match(r"^(作者|作者姓名|作者名|姓名|authors?)\s*[:：]\s*(.+)$", line, flags=re.I)
            if match:
                authors = self._split_people(match.group(2))
                if authors:
                    return authors
            compact_line = re.sub(r"\s+", "", line)
            match = re.match(r"^(作者姓名|作者名|作者|姓名)[:：](.+)$", compact_line, flags=re.I)
            if match:
                authors = self._split_people(match.group(2))
                if authors:
                    return authors

        title_index = self._find_title_line_index(lines, title)
        if title_index is not None:
            candidates = lines[title_index + 1 : title_index + 6]
            authors = self._authors_from_candidate_lines(candidates)
            if authors:
                return authors

        for index, line in enumerate(lines[:25]):
            if self._clean_title(line):
                authors = self._authors_from_candidate_lines(lines[index + 1 : index + 5])
                if authors:
                    return authors
        return []

    def _authors_from_filename(self, filename: str) -> list[str]:
        stem = Path(filename).stem
        if "_" not in stem:
            return []
        tail = stem.rsplit("_", 1)[-1].strip()
        tail = re.sub(r"^[“\"']|[”\"']$", "", tail)
        return self._split_people(tail)

    def _same_author_prefix(self, left: list[str], right: list[str]) -> bool:
        if not left or not right:
            return False
        return self._normalize_for_match(left[0]) == self._normalize_for_match(right[0])

    def _find_title_line_index(self, lines: list[str], title: str | None) -> int | None:
        if not title:
            return None
        normalized_title = self._normalize_for_match(title)
        if not normalized_title:
            return None
        for index, line in enumerate(lines[:40]):
            normalized_line = self._normalize_for_match(line)
            if normalized_line == normalized_title:
                return index
            if normalized_title in normalized_line or normalized_line in normalized_title:
                if min(len(normalized_title), len(normalized_line)) >= 8:
                    return index
        return None

    def _authors_from_candidate_lines(self, lines: list[str]) -> list[str]:
        single_char_name = self._single_char_author_from_lines(lines)
        if single_char_name:
            return [single_char_name]

        for line in lines:
            if self._is_author_section_boundary(line):
                break
            if self._is_author_candidate_line(line):
                authors = self._split_people(line)
                if authors:
                    return authors
        return []

    def _single_char_author_from_lines(self, lines: list[str]) -> str | None:
        chars: list[str] = []
        for line in lines:
            value = line.strip()
            if not value or re.fullmatch(r"[*＊#†‡§]+", value):
                continue
            if self._is_author_section_boundary(value):
                break
            if re.fullmatch(r"[\u4e00-\u9fff]", value):
                chars.append(value)
                continue
            break
        name = "".join(chars)
        if 2 <= len(name) <= 4 and not self._is_bad_author_name(name):
            return name
        return None

    def _is_author_section_boundary(self, line: str) -> bool:
        compact = re.sub(r"\s+", "", line)
        if compact in {"摘", "要", "摘要", "关键词", "关键字", "作者简介", "中图分类号", "文献标识码", "文章编号", "学术学位", "专业学位"}:
            return True
        return bool(re.match(r"^(摘要|关键词|关键字|作者简介|基金项目|参考文献|abstract|keywords?|references?)\b", line, re.I))

    def _is_author_candidate_line(self, line: str) -> bool:
        value = line.strip()
        if not value or len(value) > 120:
            return False
        if len(value) > 50 and not re.search(r"[,，、;；]", value):
            return False
        if re.search(r"[。？！.!?]", value):
            return False
        check_value = self._remove_affiliation_brackets(value)
        if re.match(r"^(摘要|关键词|关键字|基金项目|作者简介|参考文献|abstract|keywords?|references?)\b", value, re.I):
            return False
        if re.search(r"(大学|学院|研究院|研究所|中心|实验室|University|College|Institute|Center|Lab|基金|项目|课题|资助)", check_value):
            return False
        if re.search(r"[\w.+-]+@[\w.-]+\.\w+", value):
            return False
        if self._clean_title(value) and re.search(r"(研究|分析|方法|系统|平台|模型|工具|可视化|framework|study|analysis|method)", value, re.I):
            return False
        return bool(self._split_people(value))

    def _remove_affiliation_brackets(self, value: str) -> str:
        affiliation_keywords = (
            "大学|学院|研究院|研究所|中心|实验室|单位|Department|University|College|Institute|Center|Lab|School"
        )
        value = re.sub(rf"[（(][^）)]*(?:{affiliation_keywords})[^）)]*[）)]", " ", value, flags=re.I)
        return value

    def _extract_names_from_part(self, part: str) -> list[str]:
        value = part.strip()
        if not value:
            return []
        value = re.sub(r"^[\[\(（]?\d+[\]\)）]?", "", value).strip()
        value = re.sub(r"[\[\(（]?\d+[\]\)）]?$", "", value).strip()
        value = re.sub(r"^[■◆●•]+", "", value).strip()
        value = re.sub(r"[\^*_·•]+$", "", value).strip()
        value = re.sub(r"\s+", " ", value)
        value = value.strip(" ，,;；、()（）[]【】")
        if self._is_bad_author_name(value):
            return []

        if re.fullmatch(r"[\u4e00-\u9fff·]{2,4}", value):
            return [] if self._is_bad_author_name(value) else [value]
        if re.fullmatch(r"[\u4e00-\u9fff·]{5,16}", value):
            return []

        if re.fullmatch(r"[A-Za-z][A-Za-z.'-]+(?:\s+[A-Za-z][A-Za-z.'-]+){0,4}", value):
            return [value]

        return []

    def _is_bad_author_name(self, value: str) -> bool:
        if not value or len(value) < 2 or len(value) > 40:
            return True
        if re.search(r"(作者|摘要|关键词|基金|项目|文献|参考|大学|学院|研究院|研究所|中心|实验室|学位|学科|专业|研究方向|指导教师|培养单位|Department|University|Institute|College|Center|Lab)", value, re.I):
            return True
        if re.search(r"(Microsoft|Word|WPS|Admin|Administrator|User|Unknown|anonymous|Lenovo|ASUS|HP|Dell|Apple|MacBook|Windows|CNKI)", value, re.I):
            return True
        if re.fullmatch(r"[A-Za-z0-9_.-]{2,20}", value) and " " not in value:
            return True
        if re.search(r"[\d@:/\\]", value):
            return True
        if len(re.findall(r"[，,；;。.!?？]", value)) > 0:
            return True
        return False

    def _normalize_for_match(self, value: str) -> str:
        return re.sub(r"\s+", "", value).strip().lower()

    def _keywords_from_text(self, text: str) -> list[str]:
        for line in text.splitlines()[:80]:
            line = line.strip()
            match = re.match(r"^(关键词|关键字|keywords?)\s*[:：]\s*(.+)$", line, flags=re.I)
            if match:
                return self._split_keywords(match.group(2))
        return []

    def _year(self, metadata: dict) -> int | None:
        for key in ("creationDate", "modDate", "created", "modified", "date"):
            value = metadata.get(key)
            if not value:
                continue
            year = self._year_from_text(str(value))
            if year:
                return year
        return None

    def _year_from_text(self, text: str) -> int | None:
        match = re.search(r"(19[0-9]{2}|20[0-9]{2})", text)
        if not match:
            return None
        year = int(match.group(1))
        return year if 1900 <= year <= 2099 else None

    def _publication_year(self, metadata: dict, text: str) -> int | None:
        for line in text.splitlines()[:120]:
            compact = re.sub(r"\s+", "", line)
            if re.search(r"(收稿日期|出版日期|发表时间|DOI|第\d+卷|第\d+期|Vol\.?|No\.?)", compact, re.I):
                year = self._year_from_text(compact)
                if year:
                    return year
            if re.fullmatch(r"(19[0-9]{2}|20[0-9]{2})年\d{1,2}月?", compact):
                year = self._year_from_text(compact)
                if year:
                    return year
        return None

    def _source_from_text(self, text: str) -> str | None:
        label_pattern = re.compile(r"^(刊名|来源|期刊|载于|Journal|Source)\s*[:：]\s*(.+)$", re.I)
        for line in text.splitlines()[:80]:
            value = line.strip()
            match = label_pattern.match(value)
            if not match:
                continue
            source = self._clean_source_name(match.group(2))
            if source:
                return source
        return None

    def _clean_source_name(self, value: str) -> str | None:
        source = unicodedata.normalize("NFKC", value)
        source = re.sub(r"(第\s*\d+\s*卷|第\s*\d+\s*期|Vol\.?\s*\d+|No\.?\s*\d+|ISSN|CN\s*\d+).*", "", source, flags=re.I)
        source = re.sub(r"\s+", " ", source).strip(" ，,;；。")
        if not source or len(source) < 2 or len(source) > 80:
            return None
        if self._is_bad_title_line(source):
            return None
        return source

    def _language(self, text: str) -> str:
        zh = len(re.findall(r"[\u4e00-\u9fff]", text))
        en = len(re.findall(r"[A-Za-z]", text))
        if zh and en and min(zh, en) / max(zh, en) > 0.15:
            return "mixed"
        if zh > en:
            return "zh"
        if en > 20:
            return "en"
        return "unknown"

    def _document_type(self, filename: str, text: str) -> str:
        sample = f"{filename}\n{text[:1200]}".lower()
        if any(word in sample for word in ["论文", "journal", "article", "doi", "abstract"]):
            return "paper"
        if any(word in sample for word in ["项目", "报告", "project", "report"]):
            return "project_report"
        if any(word in sample for word in ["课程", "教学", "课件", "syllabus", "course"]):
            return "course_material"
        if any(word in sample for word in ["manual", "documentation", "工具文档", "使用说明"]):
            return "tool_doc"
        if any(word in sample for word in ["chapter", "章节"]):
            return "book_chapter"
        if any(word in sample for word in ["case study", "案例"]):
            return "case_study"
        return "other"

    def _institutions(self, text: str, authors: list[str] | None = None) -> list[str]:
        lines = [line.strip() for line in text[:5000].splitlines() if line.strip()]
        candidates: list[str] = []

        for line in lines[:100]:
            compact = re.sub(r"\s+", "", line)
            if re.fullmatch(r"[\u4e00-\u9fff]{2,20}大学", compact):
                candidates.append(compact)

        for index, line in enumerate(lines[:80]):
            compact = re.sub(r"\s+", "", line)
            if re.match(r"^(培养单位|所在单位|工作单位|单位|机构|院系)[:：]", compact):
                candidates.extend(self._institutions_from_line(line, authors))
            if self._line_mentions_author(line, authors):
                window = " ".join(lines[index : min(index + 4, len(lines))])
                candidates.extend(self._institutions_from_line(window, authors))
            if "作者简介" in compact:
                window = " ".join(lines[index : min(index + 5, len(lines))])
                candidates.extend(self._institutions_from_line(window, authors))

        for index, line in enumerate(lines[:40]):
            value = line.strip()
            if value.startswith(("（", "(")) and any(keyword in value for keyword in ("大学", "学院", "研究所", "中心", "University", "Institute", "College")):
                candidates.extend(self._institutions_from_line(value, authors))
            if re.search(r"(大学|学院|研究所|中心|University|Institute|College).*(\d{6}|[A-Za-z]+)$", value):
                candidates.extend(self._institutions_from_line(value, authors))

        seen: list[str] = []
        for item in candidates:
            name = self._clean_institution_name(item)
            if not name:
                continue
            if seen and re.search(r"[A-Za-z]", name) and any(re.search(r"[\u4e00-\u9fff]", existing) for existing in seen):
                continue
            key = self._normalize_for_match(name)
            if any(key == self._normalize_for_match(existing) for existing in seen):
                continue
            if any(key in self._normalize_for_match(existing) for existing in seen):
                continue
            seen = [existing for existing in seen if self._normalize_for_match(existing) not in key]
            seen.append(name)
            if len(seen) >= 2:
                break
        return seen

    def _line_mentions_author(self, line: str, authors: list[str] | None) -> bool:
        if not authors:
            return False
        normalized = self._normalize_for_match(line)
        return any(self._normalize_for_match(author) in normalized for author in authors)

    def _institutions_from_line(self, line: str, authors: list[str] | None = None) -> list[str]:
        value = unicodedata.normalize("NFKC", line)
        value = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", " ", value)
        value = re.sub(r"(作者简介|作者姓名|作者|通信作者|通讯作者|培养单位|所在单位|工作单位|单位|机构|院系)[:：]?", " ", value)
        if authors:
            for author in authors:
                value = value.replace(author, " ")
        value = re.sub(r"[(（][^()（）]*(?:ORCID|项目编号|基金|E-?mail|邮箱)[^()（）]*[)）]", " ", value, flags=re.I)
        value = re.sub(r"\b\d{5,6}\b", " ", value)
        value = re.sub(r"[;；]", "；", value)

        chunks = re.split(r"；|,|，|\n|(?<![A-Za-z])\s{2,}|(?=\d+\s*[\u4e00-\u9fffA-Za-z])", value)
        results: list[str] = []
        suffix = r"(?:大学|学院|研究院|研究所|中心|实验室|出版社|有限公司|博物馆|纪念馆|图书馆|University|College|Institute|Center|Lab|Museum|Library|School)"
        pattern = re.compile(rf"([\u4e00-\u9fffA-Za-z&·.\- ]{{2,80}}?{suffix}(?:[\u4e00-\u9fffA-Za-z&·.\- ]{{0,30}}?(?:学院|研究院|研究所|中心|实验室|College|Institute|Center|Lab|School))?)")
        for chunk in chunks:
            chunk = chunk.strip(" ()（）[]【】、:： ")
            if not chunk:
                continue
            for match in pattern.finditer(chunk):
                results.append(match.group(1))
        return results

    def _clean_institution_name(self, value: str) -> str | None:
        name = unicodedata.normalize("NFKC", value)
        name = re.sub(r"^[\d\s,，、;；()（）]+", "", name)
        name = re.sub(r"(副教授|教授|博士研究生|博士生|硕士研究生|硕士生|博士|硕士|高级工程师|工程师|讲师|研究员|助理研究员|通讯作者).*", "", name)
        name = re.sub(r"^[\u4e00-\u9fff]{2,4}\s+(?=[\u4e00-\u9fffA-Za-z&·.\- ]*(?:大学|学院|研究院|研究所|中心|实验室|出版社|有限公司))", "", name)
        name = re.sub(r"(太原|南京|北京|上海|广州|乌鲁木齐|新乡|西安|大连|长春|杭州|武汉|成都|重庆|天津)\s*$", "", name)
        name = re.sub(r"\s+", " ", name).strip(" ，,;；、()（）[]【】")
        bad_prefix = r"^(是由|由|能够与无法到|下创建|美国|英国|澳大利亚|台湾地区|国内|国外|本文|项目|研究)"
        name = re.sub(bad_prefix, "", name)
        if not name or len(name) < 2 or len(name) > 60:
            return None
        if not re.search(r"(大学|学院|研究院|研究所|中心|实验室|出版社|有限公司|博物馆|纪念馆|图书馆|University|College|Institute|Center|Lab|Museum|Library|School)", name):
            return None
        return name

    def _keywords_from_lexicon(self, text: str) -> list[str]:
        if not text:
            return []
        lower_text = text.lower()
        hits: list[str] = []
        for _, entry in iter_terms():
            aliases = entry.get("aliases") or [entry["name"]]
            if any(str(alias).lower() in lower_text for alias in aliases):
                name = entry["name"]
                if name not in hits:
                    hits.append(name)
        return hits


metadata_extraction_service = MetadataExtractionService()

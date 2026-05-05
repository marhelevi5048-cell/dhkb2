from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

import fitz
from docx import Document as DocxDocument


class TextExtractionService:
    def extract_pages(self, filename: str, content: bytes) -> list[dict]:
        extension = Path(filename).suffix.lower().lstrip(".")
        if extension == "pdf":
            return self._extract_pdf(content)
        if extension == "docx":
            return self._extract_docx(content)
        if extension in {"txt", "md"}:
            text = self._sanitize_text(content.decode("utf-8-sig"))
            return [{"page_number": None, "text": text}]
        raise ValueError(f"暂不支持解析 .{extension} 文件")

    def _extract_pdf(self, content: bytes) -> list[dict]:
        pages: list[dict] = []
        with fitz.open(stream=content, filetype="pdf") as doc:
            for index, page in enumerate(doc, start=1):
                text = self._sanitize_text(page.get_text("text")).strip()
                if text:
                    pages.append({"page_number": index, "text": text})
        if not pages:
            raise ValueError("PDF 未提取到文字，可能是扫描版文件，需要先做 OCR")
        return pages

    def _extract_docx(self, content: bytes) -> list[dict]:
        document = DocxDocument(BytesIO(content))
        parts = [p.text.strip() for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if cells:
                    parts.append(" | ".join(cells))
        text = self._sanitize_text("\n".join(parts)).strip()
        if not text:
            raise ValueError("DOCX 未提取到文字")
        return [{"page_number": None, "text": text}]

    def _sanitize_text(self, text: str) -> str:
        text = text.replace("\x00", "")
        return re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", "", text)


text_extraction_service = TextExtractionService()

from __future__ import annotations

import re


class ChunkingService:
    def split_pages(
        self,
        pages: list[dict],
        chunk_size: int = 1200,
        chunk_overlap: int = 120,
    ) -> list[dict]:
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap 必须小于 chunk_size")

        chunks: list[dict] = []
        for page in pages:
            text = self._normalize_text(page["text"])
            if not text:
                continue
            start = 0
            while start < len(text):
                end = min(start + chunk_size, len(text))
                chunks.append(
                    {
                        "chunk_index": len(chunks),
                        "page_number": page.get("page_number"),
                        "content": text[start:end],
                        "token_count": len(text[start:end]),
                        "metadata": {"start": start, "end": end},
                    }
                )
                if end == len(text):
                    break
                start = end - chunk_overlap
        if not chunks:
            raise ValueError("文本切片结果为空")
        return chunks

    def _normalize_text(self, text: str) -> str:
        text = text.replace("\x00", "")
        text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", "", text)
        lines = [line.strip() for line in text.replace("\r\n", "\n").split("\n")]
        return "\n".join(line for line in lines if line)


chunking_service = ChunkingService()

import re
import unicodedata
from pathlib import Path


SAFE_FILENAME_RE = re.compile(r"[^\w\-.]", flags=re.UNICODE)


def normalize_filename(filename: str) -> str:
    """将文件名规范化：去除特殊字符、空格转下划线、保留扩展名。"""
    path = Path(filename)
    stem = path.stem
    suffix = path.suffix.lower()
    # Unicode 规范化
    stem = unicodedata.normalize("NFC", stem)
    stem = stem.replace(" ", "_")
    stem = SAFE_FILENAME_RE.sub("", stem)
    stem = stem.strip("_.-")
    if not stem:
        stem = "file"
    return f"{stem}{suffix}"


def get_extension(filename: str) -> str:
    return Path(filename).suffix.lstrip(".").lower()


def build_object_name(document_id: str, safe_filename: str, created_at=None) -> str:
    """构建 MinIO object key: documents/{yyyy}/{mm}/{document_id}/{filename}"""
    from datetime import datetime, timezone
    dt = created_at or datetime.now(timezone.utc)
    return f"documents/{dt.year}/{dt.month:02d}/{document_id}/{safe_filename}"


def is_allowed_extension(filename: str, allowed: set[str]) -> bool:
    return get_extension(filename) in allowed

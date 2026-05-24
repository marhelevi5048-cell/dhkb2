from __future__ import annotations

import hashlib
import importlib
import math
import re
from collections import Counter
from functools import cached_property
from typing import Any

from app.core.config import settings


class LocalVectorService:
    """Small deterministic sparse-vector encoder for local RAG.

    It is not a neural embedding model. The goal is to give the system a
    no-key, no-download vector layer that works well enough for Chinese
    academic chunks and can later be swapped for bge/m3e/pgvector.
    """

    VERSION = "local-hash-v1"
    DIMENSIONS = 512
    MAX_FEATURES = 160
    DENSE_METADATA_KEY = "local_dense_vector"
    SPARSE_METADATA_KEY = "local_vector"

    def embed_sparse(self, text: str) -> dict[str, Any]:
        features = self._features(text)
        if not features:
            return self._empty_vector()

        weighted: dict[int, float] = {}
        for feature, count in Counter(features).items():
            index = self._hash_index(feature)
            sign = self._hash_sign(feature)
            weight = (1.0 + math.log(count)) * self._feature_weight(feature) * sign
            weighted[index] = weighted.get(index, 0.0) + weight

        items = sorted(weighted.items(), key=lambda item: abs(item[1]), reverse=True)[
            : self.MAX_FEATURES
        ]
        norm = math.sqrt(sum(value * value for _, value in items)) or 1.0
        normalized = sorted((index, value / norm) for index, value in items)

        return {
            "version": self.VERSION,
            "dimensions": self.DIMENSIONS,
            "indices": [index for index, _ in normalized],
            "values": [round(value, 6) for _, value in normalized],
        }

    def similarity(self, left: dict[str, Any] | None, right: dict[str, Any] | None) -> float:
        if not self._is_compatible(left) or not self._is_compatible(right):
            return 0.0

        left_indices = left.get("indices") or []
        left_values = left.get("values") or []
        right_indices = right.get("indices") or []
        right_values = right.get("values") or []
        if not left_indices or not right_indices:
            return 0.0

        left_map = dict(zip(left_indices, left_values, strict=False))
        dot = 0.0
        for index, value in zip(right_indices, right_values, strict=False):
            dot += float(value) * float(left_map.get(index, 0.0))
        return max(dot, 0.0)

    def embed_query(self, text: str) -> dict[str, Any]:
        payload: dict[str, Any] = {"sparse": self.embed_sparse(text)}
        dense_vector = self.try_embed_dense(text)
        if dense_vector:
            payload["dense"] = dense_vector
        return payload

    def has_query_vector(self, payload: dict[str, Any]) -> bool:
        sparse = payload.get("sparse") or {}
        dense = payload.get("dense") or {}
        return bool(sparse.get("indices") or dense.get("values"))

    def hybrid_similarity(self, query_payload: dict[str, Any], chunk_metadata: dict[str, Any] | None) -> float:
        metadata = chunk_metadata or {}
        sparse_similarity = self.similarity(query_payload.get("sparse"), metadata.get(self.SPARSE_METADATA_KEY))
        dense_similarity = self.dense_similarity(query_payload.get("dense"), metadata.get(self.DENSE_METADATA_KEY))
        if dense_similarity > 0:
            return dense_similarity * 0.72 + sparse_similarity * 0.28
        return sparse_similarity

    def dense_backend_configured(self) -> bool:
        return self._dense_backend_requested() and bool(settings.LOCAL_EMBEDDING_MODEL)

    def dense_version(self) -> str:
        model_name = settings.LOCAL_EMBEDDING_MODEL or "unconfigured"
        return f"sentence-transformers:{model_name}"

    def embed_dense(self, text: str) -> dict[str, Any]:
        if not self.dense_backend_configured():
            raise RuntimeError(
                "LOCAL_EMBEDDING_BACKEND must be sentence-transformers and LOCAL_EMBEDDING_MODEL must be set."
            )

        model = self._dense_model
        truncated = str(text or "")[: settings.LOCAL_EMBEDDING_MAX_CHARS]
        vector = model.encode(truncated, normalize_embeddings=True)
        raw_values = vector.tolist() if hasattr(vector, "tolist") else list(vector)
        return self._dense_vector_payload(raw_values)

    def embed_dense_batch(self, texts: list[str], batch_size: int = 8) -> list[dict[str, Any]]:
        if not self.dense_backend_configured():
            raise RuntimeError(
                "LOCAL_EMBEDDING_BACKEND must be sentence-transformers and LOCAL_EMBEDDING_MODEL must be set."
            )
        if not texts:
            return []

        model = self._dense_model
        truncated = [str(text or "")[: settings.LOCAL_EMBEDDING_MAX_CHARS] for text in texts]
        vectors = model.encode(
            truncated,
            normalize_embeddings=True,
            batch_size=batch_size,
            show_progress_bar=False,
        )
        payloads: list[dict[str, Any]] = []
        for vector in vectors:
            raw_values = vector.tolist() if hasattr(vector, "tolist") else list(vector)
            payloads.append(self._dense_vector_payload(raw_values))
        return payloads

    def _dense_vector_payload(self, raw_values: list[float]) -> dict[str, Any]:
        values = [round(float(value), 6) for value in raw_values]
        return {
            "version": self.dense_version(),
            "backend": "sentence-transformers",
            "model": settings.LOCAL_EMBEDDING_MODEL,
            "dimensions": len(values),
            "values": values,
        }

    def try_embed_dense(self, text: str) -> dict[str, Any] | None:
        if not self.dense_backend_configured():
            return None
        try:
            return self.embed_dense(text)
        except Exception:
            return None

    def dense_similarity(self, left: dict[str, Any] | None, right: dict[str, Any] | None) -> float:
        if not self._is_dense_compatible(left, right):
            return 0.0
        left_values = left.get("values") or []
        right_values = right.get("values") or []
        dot = sum(float(a) * float(b) for a, b in zip(left_values, right_values, strict=False))
        return max(dot, 0.0)

    def text_hash(self, text: str) -> str:
        normalized = " ".join(str(text or "").split())
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def query_text(
        self,
        *,
        question: str,
        constraints: str | None = None,
        entity_names: list[str] | None = None,
        graph_terms: list[str] | None = None,
    ) -> str:
        values = [question, constraints or ""]
        values.extend(entity_names or [])
        values.extend(graph_terms or [])
        return "\n".join(value for value in values if value and str(value).strip())

    def _empty_vector(self) -> dict[str, Any]:
        return {
            "version": self.VERSION,
            "dimensions": self.DIMENSIONS,
            "indices": [],
            "values": [],
        }

    def _dense_backend_requested(self) -> bool:
        backend = str(settings.LOCAL_EMBEDDING_BACKEND or "").strip().lower().replace("_", "-")
        return backend in {"sentence-transformers", "sentence-transformer", "dense"}

    @cached_property
    def _dense_model(self):
        module = importlib.import_module("sentence_transformers")
        model_cls = getattr(module, "SentenceTransformer")
        return model_cls(settings.LOCAL_EMBEDDING_MODEL)

    def _is_compatible(self, vector: dict[str, Any] | None) -> bool:
        return bool(
            vector
            and vector.get("version") == self.VERSION
            and vector.get("dimensions") == self.DIMENSIONS
            and isinstance(vector.get("indices"), list)
            and isinstance(vector.get("values"), list)
        )

    def _is_dense_compatible(
        self,
        left: dict[str, Any] | None,
        right: dict[str, Any] | None,
    ) -> bool:
        return bool(
            left
            and right
            and left.get("version") == right.get("version")
            and left.get("dimensions") == right.get("dimensions")
            and isinstance(left.get("values"), list)
            and isinstance(right.get("values"), list)
        )

    def _hash_index(self, feature: str) -> int:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        return int.from_bytes(digest, "big") % self.DIMENSIONS

    def _hash_sign(self, feature: str) -> float:
        digest = hashlib.blake2b(f"sign:{feature}".encode("utf-8"), digest_size=1).digest()
        return 1.0 if digest[0] % 2 == 0 else -1.0

    def _feature_weight(self, feature: str) -> float:
        if re.search(r"(知识图谱|关系网络|社会网络|文本挖掘|可视化|实体识别|工具|平台|模型)", feature):
            return 1.8
        if re.search(r"[\u4e00-\u9fff]{4,}", feature):
            return 1.35
        if re.search(r"[A-Za-z]", feature):
            return 1.15
        return 1.0

    def _features(self, text: str) -> list[str]:
        normalized = " ".join(str(text or "").lower().split())
        if not normalized:
            return []

        features: list[str] = []
        features.extend(re.findall(r"[a-z][a-z0-9+_.-]{1,40}", normalized))

        domain_phrases = re.findall(
            r"[\u4e00-\u9fffA-Za-z0-9]{0,10}"
            r"(?:知识图谱|关系网络|文本挖掘|数据可视化|可视化|实体识别|"
            r"社会网络分析|空间分析|数字人文|工具选型|历史地理信息化)"
            r"[\u4e00-\u9fffA-Za-z0-9]{0,10}",
            normalized,
        )
        features.extend(domain_phrases)

        for segment in re.findall(r"[\u4e00-\u9fff]{2,80}", normalized):
            features.extend(self._char_ngrams(segment, 2))
            features.extend(self._char_ngrams(segment, 3))
            if len(segment) >= 4:
                features.extend(self._char_ngrams(segment, 4))

        return [feature for feature in features if 2 <= len(feature) <= 48]

    def _char_ngrams(self, value: str, size: int) -> list[str]:
        if len(value) < size:
            return []
        return [value[index : index + size] for index in range(0, len(value) - size + 1)]


local_vector_service = LocalVectorService()

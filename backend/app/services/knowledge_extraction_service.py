from __future__ import annotations

import re
from collections import defaultdict

from app.services.knowledge_lexicon import iter_terms
from app.services.knowledge_ontology import METHOD_FAMILY_BY_METHOD, RELATION_RULES, SAME_TYPE_RELATIONS


class KnowledgeExtractionService:
    """Rule-based extractor for the problem-scenario-method-technology-tool graph."""

    def extract_from_chunks(self, chunks: list[dict]) -> tuple[list[dict], list[dict]]:
        mentions: list[dict] = []
        relations: list[dict] = []

        for chunk in chunks:
            chunk_mentions = self._extract_mentions(chunk["content"])
            mentions.extend(
                {
                    **mention,
                    "chunk_index": chunk["chunk_index"],
                    "evidence_text": self._evidence(chunk["content"], mention["matched_text"]),
                }
                for mention in chunk_mentions
            )
            relations.extend(
                self._build_relations(
                    chunk_mentions,
                    chunk["chunk_index"],
                    chunk["content"],
                )
            )

        return self._merge_mentions(mentions), self._merge_relations(relations)

    def _extract_mentions(self, text: str) -> list[dict]:
        found: list[dict] = []
        for entity_type, entry in iter_terms():
            aliases = entry.get("aliases") or [entry["name"]]
            count = 0
            matched_text = entry["name"]
            positions: list[int] = []
            for alias in aliases:
                alias_text = str(alias)
                alias_positions = self._find_alias_positions(text, alias_text)
                if alias_positions:
                    count += len(alias_positions)
                    positions.extend(alias_positions)
                    matched_text = alias_text
            if count:
                found.append(
                    {
                        "entity_type": entity_type,
                        "name": entry["name"],
                        "aliases": aliases,
                        "description": entry.get("description"),
                        "metadata": entry.get("metadata", {}),
                        "frequency": count,
                        "matched_text": matched_text,
                        "first_position": min(positions) if positions else 0,
                    }
                )
        return self._with_inferred_method_families(found)

    def _with_inferred_method_families(self, mentions: list[dict]) -> list[dict]:
        """Attach a broad method-family node to concrete methods.

        Example: if a chunk mentions "命名实体识别", the graph should also know
        that this belongs to "文本分析".  This gives the ontology a useful
        concept -> concrete method hierarchy even when the paper only names the
        concrete method.
        """
        by_key = {(item["entity_type"], item["name"]): item for item in mentions}
        for mention in list(mentions):
            if mention["entity_type"] != "method":
                continue
            family_name = METHOD_FAMILY_BY_METHOD.get(mention["name"])
            if not family_name:
                continue
            key = ("method_family", family_name)
            existing = by_key.get(key)
            if existing:
                existing["frequency"] += mention["frequency"]
                existing["first_position"] = min(existing["first_position"], mention["first_position"])
                continue
            inferred = {
                "entity_type": "method_family",
                "name": family_name,
                "aliases": [family_name],
                "description": f"由具体方法“{mention['name']}”归入的方法门类。",
                "metadata": {
                    "ontology_inferred": True,
                    "inferred_from": mention["name"],
                },
                "frequency": mention["frequency"],
                "matched_text": mention["matched_text"],
                "first_position": mention["first_position"],
            }
            mentions.append(inferred)
            by_key[key] = inferred
        return mentions

    def _find_alias_positions(self, text: str, alias: str) -> list[int]:
        if not alias:
            return []
        if re.search(r"[A-Za-z0-9]", alias):
            pattern = rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])"
            return [match.start() for match in re.finditer(pattern, text, flags=re.I)]
        return [match.start() for match in re.finditer(re.escape(alias), text)]

    def _build_relations(self, mentions: list[dict], chunk_index: int, content: str) -> list[dict]:
        by_type: dict[str, list[dict]] = defaultdict(list)
        for mention in mentions:
            by_type[mention["entity_type"]].append(mention)

        relations: list[dict] = []
        for rule in RELATION_RULES:
            source_items = by_type.get(rule["source"], [])
            target_items = by_type.get(rule["target"], [])
            for source in source_items:
                for target in target_items:
                    if source["name"] == target["name"]:
                        continue
                    relations.append(
                        self._relation(
                            source,
                            target,
                            rule["type"],
                            chunk_index,
                            content,
                            rule["weight"],
                        )
                    )

        for entity_type, relation_type in SAME_TYPE_RELATIONS.items():
            items = by_type.get(entity_type, [])
            for index, source in enumerate(items):
                for target in items[index + 1 :]:
                    relations.append(
                        self._relation(
                            source,
                            target,
                            relation_type,
                            chunk_index,
                            content,
                            4,
                        )
                    )

        for tech in by_type.get("technology", []):
            for tool in by_type.get("tool", []):
                if self._near(tech, tool, max_distance=260):
                    relations.append(
                        self._relation(
                            tech,
                            tool,
                            "compatible_with",
                            chunk_index,
                            content,
                            8,
                        )
                    )
        return relations

    def _relation(
        self,
        source: dict,
        target: dict,
        relation_type: str,
        chunk_index: int,
        content: str,
        base_weight: int,
    ) -> dict:
        proximity_bonus = 6 if self._near(source, target) else 0
        weight = base_weight + source["frequency"] + target["frequency"] + proximity_bonus
        matched = source["matched_text"] if source["first_position"] <= target["first_position"] else target["matched_text"]
        return {
            "source_type": source["entity_type"],
            "source_name": source["name"],
            "target_type": target["entity_type"],
            "target_name": target["name"],
            "relation_type": relation_type,
            "weight": weight,
            "chunk_index": chunk_index,
            "evidence_text": self._relation_evidence(content, source, target),
            "metadata": {
                "source_frequency": source["frequency"],
                "target_frequency": target["frequency"],
                "distance": abs(source["first_position"] - target["first_position"]),
                "matched_text": matched,
            },
        }

    def _near(self, source: dict, target: dict, max_distance: int = 420) -> bool:
        return abs(source["first_position"] - target["first_position"]) <= max_distance

    def _merge_mentions(self, mentions: list[dict]) -> list[dict]:
        merged: dict[tuple, dict] = {}
        for item in mentions:
            key = (item["chunk_index"], item["entity_type"], item["name"])
            if key not in merged:
                merged[key] = item
            else:
                merged[key]["frequency"] += item["frequency"]
                merged[key]["first_position"] = min(
                    merged[key]["first_position"],
                    item["first_position"],
                )
        return list(merged.values())

    def _merge_relations(self, relations: list[dict]) -> list[dict]:
        merged: dict[tuple, dict] = {}
        for item in relations:
            key = (
                item["chunk_index"],
                item["source_type"],
                item["source_name"],
                item["target_type"],
                item["target_name"],
                item["relation_type"],
            )
            if key not in merged:
                merged[key] = item
            else:
                merged[key]["weight"] += item["weight"]
        return list(merged.values())

    def _evidence(self, text: str, matched: str) -> str:
        lower_text = text.lower()
        index = lower_text.find(matched.lower())
        if index < 0:
            return text[:260]
        start = max(0, index - 90)
        end = min(len(text), index + len(matched) + 190)
        return text[start:end].strip()

    def _relation_evidence(self, text: str, source: dict, target: dict) -> str:
        source_start = int(source.get("first_position") or 0)
        target_start = int(target.get("first_position") or 0)
        source_end = source_start + len(str(source.get("matched_text") or source.get("name") or ""))
        target_end = target_start + len(str(target.get("matched_text") or target.get("name") or ""))
        start = max(0, min(source_start, target_start) - 100)
        end = min(len(text), max(source_end, target_end) + 220)
        return text[start:end].strip()


knowledge_extraction_service = KnowledgeExtractionService()

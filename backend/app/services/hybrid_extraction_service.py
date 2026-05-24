from __future__ import annotations

import json
import re
from collections import defaultdict
from typing import Any

from loguru import logger

from app.core.config import settings
from app.services.knowledge_lexicon import iter_terms
from app.services.knowledge_ontology import ENTITY_TYPE_LABELS, RELATION_TYPE_LABELS
from app.services.llm_client_service import llm_client_service


ENTITY_TYPES = set(ENTITY_TYPE_LABELS)
RELATION_TYPES = set(RELATION_TYPE_LABELS) | {
    "applies_to",
    "uses_data",
    "belongs_to_family",
    "part_of",
}


class HybridExtractionService:
    """Hybrid extraction layer for candidates outside the committed graph.

    The committed graph stays deterministic: only ontology/lexicon rule hits are
    written as formal entities and relations. This service finds extra terms and
    plausible links as candidates, then stores the evidence for later review or
    optional LLM confirmation.
    """

    _DOMAIN_TERMS: tuple[dict, ...] = (
        {
            "name": "TEI",
            "aliases": ["TEI", "Text Encoding Initiative"],
            "entity_type": "technology",
            "confidence": 84,
            "reason": "TEI 是数字人文中常见的文本编码标准，适合进入候选知识库。",
        },
        {
            "name": "IIIF",
            "aliases": ["IIIF", "International Image Interoperability Framework"],
            "entity_type": "technology",
            "confidence": 84,
            "reason": "IIIF 是图像资源互操作与展示中的常见技术框架。",
        },
        {
            "name": "Dublin Core",
            "aliases": ["Dublin Core", "DCMI"],
            "entity_type": "theory",
            "confidence": 82,
            "reason": "Dublin Core 常作为数字资源元数据模型或规范使用。",
        },
        {
            "name": "Europeana Data Model",
            "aliases": ["Europeana Data Model", "EDM"],
            "entity_type": "theory",
            "confidence": 82,
            "reason": "Europeana Data Model 是文化遗产聚合与关联中的典型数据模型。",
        },
        {
            "name": "SKOS",
            "aliases": ["SKOS", "Simple Knowledge Organization System"],
            "entity_type": "technology",
            "confidence": 78,
            "reason": "SKOS 常用于词表、主题表和知识组织系统表达。",
        },
        {
            "name": "SHACL",
            "aliases": ["SHACL"],
            "entity_type": "technology",
            "confidence": 76,
            "reason": "SHACL 可用于 RDF 图数据约束与质量校验。",
        },
        {
            "name": "BERT",
            "aliases": ["BERT", "SciBERT", "RoBERTa"],
            "entity_type": "technology",
            "confidence": 76,
            "reason": "BERT 类预训练模型常用于文本分类、实体识别和语义检索。",
        },
        {
            "name": "FAIR 原则",
            "aliases": ["FAIR", "FAIR principles", "FAIR Principles"],
            "entity_type": "theory",
            "confidence": 74,
            "reason": "FAIR 原则常用于说明数据可发现、可获取、可互操作和可复用。",
        },
        {
            "name": "用户画像",
            "aliases": ["用户画像", "user model", "user profile", "user profiling"],
            "entity_type": "method",
            "confidence": 70,
            "reason": "用户画像可作为工具推荐或个性化服务中的建模方法。",
        },
        {
            "name": "参与式设计",
            "aliases": ["参与式设计", "participatory design", "human-centered design"],
            "entity_type": "method",
            "confidence": 68,
            "reason": "参与式设计常用于公共文化服务和数字人文平台设计研究。",
        },
    )

    _PLACE_TERMS: tuple[dict, ...] = (
        {"name": "敦煌", "aliases": ["敦煌", "Dunhuang"], "confidence": 88},
        {"name": "吐鲁番", "aliases": ["吐鲁番"], "confidence": 86},
        {"name": "敦煌石窟", "aliases": ["敦煌石窟", "莫高窟"], "confidence": 88},
        {"name": "泉州", "aliases": ["泉州", "Quanzhou"], "confidence": 84},
        {"name": "宁夏", "aliases": ["宁夏"], "confidence": 84},
        {"name": "徽州", "aliases": ["徽州"], "confidence": 84},
        {"name": "威尼斯", "aliases": ["威尼斯", "Venice"], "confidence": 84},
        {"name": "云冈", "aliases": ["云冈", "云冈石窟"], "confidence": 84},
        {"name": "里耶", "aliases": ["里耶", "里耶秦简"], "confidence": 82},
        {"name": "龙泉", "aliases": ["龙泉", "龙泉青瓷"], "confidence": 82},
        {"name": "黄鹤楼", "aliases": ["黄鹤楼"], "confidence": 82},
        {"name": "贺兰山", "aliases": ["贺兰山"], "confidence": 82},
        {"name": "少林寺", "aliases": ["少林寺"], "confidence": 82},
        {"name": "黄河", "aliases": ["黄河"], "confidence": 82},
        {"name": "苏州", "aliases": ["苏州"], "confidence": 80},
        {"name": "镇江", "aliases": ["镇江"], "confidence": 80},
        {"name": "扬州", "aliases": ["扬州"], "confidence": 80},
        {"name": "上海", "aliases": ["上海"], "confidence": 80},
        {"name": "北京", "aliases": ["北京"], "confidence": 80},
        {"name": "南京", "aliases": ["南京"], "confidence": 80},
        {"name": "重庆", "aliases": ["重庆"], "confidence": 80},
        {"name": "宁波", "aliases": ["宁波"], "confidence": 80},
        {"name": "武汉", "aliases": ["武汉"], "confidence": 80},
        {"name": "福建", "aliases": ["福建"], "confidence": 80},
        {"name": "四川", "aliases": ["四川"], "confidence": 80},
        {"name": "甘肃", "aliases": ["甘肃"], "confidence": 80},
        {"name": "湖南", "aliases": ["湖南"], "confidence": 80},
        {"name": "广西", "aliases": ["广西"], "confidence": 80},
        {"name": "黑龙江", "aliases": ["黑龙江"], "confidence": 80},
        {"name": "内蒙古", "aliases": ["内蒙古"], "confidence": 80},
        {"name": "山西", "aliases": ["山西"], "confidence": 78},
        {"name": "辽宁", "aliases": ["辽宁"], "confidence": 78},
        {"name": "海南", "aliases": ["海南"], "confidence": 78},
        {"name": "伦敦", "aliases": ["伦敦", "London"], "confidence": 78},
        {"name": "牛津", "aliases": ["牛津", "Oxford"], "confidence": 78},
        {"name": "剑桥", "aliases": ["剑桥", "Cambridge"], "confidence": 78},
        {"name": "斯坦福", "aliases": ["斯坦福", "Stanford"], "confidence": 78},
        {"name": "耶鲁", "aliases": ["耶鲁", "Yale"], "confidence": 78},
        {"name": "澳大利亚", "aliases": ["澳大利亚", "Australia"], "confidence": 78},
        {"name": "英国", "aliases": ["英国", "United Kingdom"], "confidence": 78},
        {"name": "美国", "aliases": ["美国", "United States"], "confidence": 78},
        {"name": "法国", "aliases": ["法国", "France"], "confidence": 78},
        {"name": "德国", "aliases": ["德国", "Germany"], "confidence": 78},
        {"name": "加拿大", "aliases": ["加拿大", "Canada"], "confidence": 78},
    )

    _INSTANCE_PARENTS: dict[str, tuple[str, str]] = {
        "place": ("data_object", "地点"),
        "person": ("data_object", "人物"),
        "organization": ("data_object", "机构"),
        "work": ("data_object", "作品"),
        "event": ("data_object", "事件"),
        "project": ("case", "案例"),
    }

    _INSTANCE_TERMS: tuple[dict, ...] = (
        # 人物实例
        {"name": "谭延闿", "aliases": ["谭延闿"], "entity_type": "person", "confidence": 86},
        {"name": "曾国藩", "aliases": ["曾国藩"], "entity_type": "person", "confidence": 86},
        {"name": "张謇", "aliases": ["张謇"], "entity_type": "person", "confidence": 84},
        {"name": "徐永昌", "aliases": ["徐永昌"], "entity_type": "person", "confidence": 84},
        {"name": "乾隆", "aliases": ["乾隆", "乾隆皇帝"], "entity_type": "person", "confidence": 82},
        {"name": "鲁迅", "aliases": ["鲁迅"], "entity_type": "person", "confidence": 82},
        {"name": "朱元璋", "aliases": ["朱元璋"], "entity_type": "person", "confidence": 82},
        {"name": "松尾芭蕉", "aliases": ["松尾芭蕉"], "entity_type": "person", "confidence": 82},
        {"name": "万玛才旦", "aliases": ["万玛才旦"], "entity_type": "person", "confidence": 80},
        # 机构实例
        {"name": "敦煌研究院", "aliases": ["敦煌研究院"], "entity_type": "organization", "confidence": 86},
        {"name": "上海图书馆", "aliases": ["上海图书馆"], "entity_type": "organization", "confidence": 84},
        {"name": "国家图书馆", "aliases": ["国家图书馆", "中国国家图书馆"], "entity_type": "organization", "confidence": 84},
        {"name": "北京大学", "aliases": ["北京大学"], "entity_type": "organization", "confidence": 82},
        {"name": "斯坦福大学", "aliases": ["斯坦福大学", "Stanford University"], "entity_type": "organization", "confidence": 82},
        {"name": "耶鲁大学", "aliases": ["耶鲁大学", "Yale University"], "entity_type": "organization", "confidence": 82},
        {"name": "剑桥大学图书馆", "aliases": ["剑桥大学图书馆"], "entity_type": "organization", "confidence": 82},
        {"name": "伦敦大学学院", "aliases": ["伦敦大学学院", "University College London", "UCL"], "entity_type": "organization", "confidence": 82},
        {"name": "天一阁博物院", "aliases": ["天一阁博物院"], "entity_type": "organization", "confidence": 82},
        {"name": "上海博物馆", "aliases": ["上海博物馆"], "entity_type": "organization", "confidence": 82},
        # 项目和平台实例
        {"name": "数字敦煌", "aliases": ["数字敦煌", "Digital Dunhuang"], "entity_type": "project", "confidence": 90},
        {"name": "威尼斯时光机", "aliases": ["威尼斯时光机", "Venice Time Machine"], "entity_type": "project", "confidence": 88},
        {"name": "ORBIS", "aliases": ["ORBIS"], "entity_type": "project", "confidence": 84},
        {"name": "CBDB", "aliases": ["CBDB", "中国历代人物传记资料库"], "entity_type": "project", "confidence": 84},
        {"name": "DocuSky", "aliases": ["DocuSky"], "entity_type": "project", "confidence": 84},
        {"name": "Pleiades", "aliases": ["Pleiades"], "entity_type": "project", "confidence": 82},
        {"name": "World Historical Gazetteer", "aliases": ["World Historical Gazetteer", "WHG"], "entity_type": "project", "confidence": 82},
        {"name": "SUCHO", "aliases": ["SUCHO", "在线拯救乌克兰文化遗产"], "entity_type": "project", "confidence": 82},
        {"name": "NewsEye", "aliases": ["NewsEye"], "entity_type": "project", "confidence": 82},
        {"name": "搜韵网", "aliases": ["搜韵网"], "entity_type": "project", "confidence": 80},
        {"name": "古音小镜", "aliases": ["古音小镜"], "entity_type": "project", "confidence": 80},
        {"name": "汉语统一时间标尺平台", "aliases": ["汉语统一时间标尺平台"], "entity_type": "project", "confidence": 80},
        {"name": "数字历史黄河", "aliases": ["数字历史黄河"], "entity_type": "project", "confidence": 80},
        {"name": "跟着档案观上海", "aliases": ["跟着档案观上海"], "entity_type": "project", "confidence": 80},
        {"name": "书香江淮", "aliases": ["书香江淮"], "entity_type": "project", "confidence": 80},
        # 作品实例
        {"name": "谭延闿日记", "aliases": ["《谭延闿日记》", "谭延闿日记"], "entity_type": "work", "confidence": 88},
        {"name": "曾国藩日记", "aliases": ["《曾国藩日记》", "曾国藩日记"], "entity_type": "work", "confidence": 88},
        {"name": "全唐诗", "aliases": ["《全唐诗》", "全唐诗"], "entity_type": "work", "confidence": 86},
        {"name": "妇女杂志", "aliases": ["《妇女杂志》", "妇女杂志"], "entity_type": "work", "confidence": 84},
        {"name": "太平御览", "aliases": ["《太平御览》", "太平御览"], "entity_type": "work", "confidence": 84},
        {"name": "医方考", "aliases": ["《医方考》", "医方考"], "entity_type": "work", "confidence": 84},
        {"name": "金匮要略", "aliases": ["《金匮要略》", "金匮要略"], "entity_type": "work", "confidence": 84},
        {"name": "道德宝章", "aliases": ["《道德宝章》", "道德宝章"], "entity_type": "work", "confidence": 82},
        {"name": "汉书", "aliases": ["《汉书》", "汉书"], "entity_type": "work", "confidence": 82},
        {"name": "明史", "aliases": ["《明史》", "明史"], "entity_type": "work", "confidence": 82},
    )

    _CAPITALIZED_TERM = re.compile(
        r"\b(?:[A-Z][A-Za-z0-9-]{1,24})(?:\s+[A-Z][A-Za-z0-9-]{1,24}){0,4}\b"
    )
    _WORK_TITLE = re.compile(r"《([^》]{2,36})》")
    _ORG_SUFFIX_TERM = re.compile(
        r"[\u4e00-\u9fff]{2,24}(?:大学|图书馆|档案馆|博物馆|博物院|研究院|研究所|纪念馆)"
    )
    _CHINESE_PLACE_SUFFIX_TERM = re.compile(
        r"[\u4e00-\u9fff]{2,10}(?:省|市|县|区|州|府|镇|村|乡|山|河|湖|岛|港|寺|窟|石窟|遗址|地区)"
    )
    _GENERIC_HINTS = (
        "archive",
        "database",
        "data model",
        "framework",
        "gazetteer",
        "graph",
        "iiif",
        "model",
        "ontology",
        "platform",
        "rdf",
        "tei",
        "tool",
        "transformer",
        "wikidata",
    )
    _GENERIC_EXACT_NOISE = {
        "archive",
        "archives",
        "database",
        "databases",
        "digital archive",
        "digital archives",
        "digital humanities",
        "digital library",
        "digital libraries",
        "framework",
        "graphic",
        "graph",
        "graphs",
        "knowledge graph",
        "knowledge graphs",
        "model",
        "models",
        "modeling",
        "platform",
        "tool",
        "tools",
        "user modeling",
    }
    _NOISE_TERMS = {
        "abstract",
        "china",
        "chinese",
        "copyright",
        "figure",
        "introduction",
        "keywords",
        "references",
        "university",
    }
    _PLACE_NOISE = (
        "大学",
        "学院",
        "学校",
        "图书馆",
        "档案馆",
        "博物馆",
        "纪念馆",
        "研究院",
        "研究所",
        "出版社",
        "数据库",
        "知识库",
        "平台",
        "系统",
        "项目",
        "领域",
        "问题",
        "方法",
        "资源",
        "服务",
    )
    _WORK_NOISE = ("研究", "分析", "路径", "策略", "启示", "方法", "视角", "视域", "题目")
    _ORG_NOISE = (
        "高校图书馆",
        "公共图书馆",
        "大学图书馆",
        "图书馆数字人文",
        "中国图书馆",
        "数字图书馆",
    )

    async def extract_candidates(
        self,
        *,
        chunks: list[dict],
        rule_mentions: list[dict],
        rule_relations: list[dict],
    ) -> list[dict]:
        if not settings.HYBRID_EXTRACTION_ENABLED:
            return []

        known_aliases = self._known_aliases()
        formal_entities = {
            (item.get("entity_type"), self._norm(item.get("name", "")))
            for item in rule_mentions
        }
        formal_relations = {
            (
                item.get("chunk_index"),
                item.get("relation_type"),
                item.get("source_type"),
                self._norm(item.get("source_name", "")),
                item.get("target_type"),
                self._norm(item.get("target_name", "")),
            )
            for item in rule_relations
        }

        candidates = self._mine_local_candidates(
            chunks=chunks,
            rule_mentions=rule_mentions,
            known_aliases=known_aliases,
            formal_entities=formal_entities,
            formal_relations=formal_relations,
        )
        candidates.extend(
            await self._extract_llm_candidates(
                chunks=chunks,
                existing_candidates=candidates,
                known_aliases=known_aliases,
                formal_entities=formal_entities,
                formal_relations=formal_relations,
            )
        )
        return self._dedupe_candidates(candidates)[:180]

    def _mine_local_candidates(
        self,
        *,
        chunks: list[dict],
        rule_mentions: list[dict],
        known_aliases: set[str],
        formal_entities: set[tuple[str | None, str]],
        formal_relations: set[tuple],
    ) -> list[dict]:
        candidates: list[dict] = []
        mentions_by_chunk: dict[int, list[dict]] = defaultdict(list)
        for mention in rule_mentions:
            mentions_by_chunk[int(mention.get("chunk_index") or 0)].append(mention)

        candidate_entities_by_chunk: dict[int, list[dict]] = defaultdict(list)
        for chunk in chunks:
            text = chunk.get("content") or ""
            chunk_index = int(chunk.get("chunk_index") or 0)
            for item in self._find_domain_terms(text):
                if self._should_skip_entity(item["entity_type"], item["name"], known_aliases, formal_entities):
                    continue
                candidate = {
                    "candidate_type": "entity",
                    "status": "pending",
                    "source": "term_mining",
                    "chunk_index": chunk_index,
                    "entity_type": item["entity_type"],
                    "name": item["name"],
                    "confidence": item["confidence"],
                    "evidence_text": self._evidence(text, item["start"], item["matched_text"]),
                    "reason": item["reason"],
                    "metadata": {
                        "matched_text": item["matched_text"],
                        "first_position": item["start"],
                        "extractor": "domain_term_mining",
                    },
                }
                candidates.append(candidate)
                candidate_entities_by_chunk[chunk_index].append(candidate)

            for item in self._find_generic_terms(text):
                if self._should_skip_entity(item["entity_type"], item["name"], known_aliases, formal_entities):
                    continue
                candidate = {
                    "candidate_type": "entity",
                    "status": "pending",
                    "source": "term_mining",
                    "chunk_index": chunk_index,
                    "entity_type": item["entity_type"],
                    "name": item["name"],
                    "confidence": item["confidence"],
                    "evidence_text": self._evidence(text, item["start"], item["matched_text"]),
                    "reason": item["reason"],
                    "metadata": {
                        "matched_text": item["matched_text"],
                        "first_position": item["start"],
                        "extractor": "generic_term_mining",
                    },
                }
                candidates.append(candidate)
                candidate_entities_by_chunk[chunk_index].append(candidate)

            for item in self._find_place_instances(text):
                if self._should_skip_entity(item["entity_type"], item["name"], known_aliases, formal_entities):
                    continue
                candidate = {
                    "candidate_type": "entity",
                    "status": "pending",
                    "source": "instance_mining",
                    "chunk_index": chunk_index,
                    "entity_type": item["entity_type"],
                    "name": item["name"],
                    "confidence": item["confidence"],
                    "evidence_text": self._evidence(text, item["start"], item["matched_text"]),
                    "reason": item["reason"],
                    "metadata": {
                        "matched_text": item["matched_text"],
                        "first_position": item["start"],
                        "extractor": item["extractor"],
                        "broader_type": item.get("broader_type") or self._instance_parent(item["entity_type"])[0],
                        "broader_name": item.get("broader_name") or self._instance_parent(item["entity_type"])[1],
                    },
                }
                candidates.append(candidate)
                candidate_entities_by_chunk[chunk_index].append(candidate)
                relation = self._instance_relation_candidate(candidate, text, formal_relations)
                if relation:
                    candidates.append(relation)

        for chunk in chunks:
            chunk_index = int(chunk.get("chunk_index") or 0)
            text = chunk.get("content") or ""
            for entity_candidate in candidate_entities_by_chunk.get(chunk_index, []):
                for mention in mentions_by_chunk.get(chunk_index, []):
                    relation = self._candidate_relation(entity_candidate, mention, text, formal_relations)
                    if relation:
                        candidates.append(relation)

        return candidates

    async def _extract_llm_candidates(
        self,
        *,
        chunks: list[dict],
        existing_candidates: list[dict],
        known_aliases: set[str],
        formal_entities: set[tuple[str | None, str]],
        formal_relations: set[tuple],
    ) -> list[dict]:
        if not settings.HYBRID_EXTRACTION_LLM_ENABLED or not llm_client_service.current_config():
            return []

        selected = self._select_llm_chunks(chunks, existing_candidates)
        if not selected:
            return []

        try:
            content = await llm_client_service.chat(
                system_prompt=self._llm_system_prompt(),
                user_prompt=self._llm_user_prompt(selected),
                max_tokens=1400,
            )
            payload = self._parse_json_payload(content)
        except Exception as exc:
            logger.warning("Hybrid LLM extraction skipped: {}", exc)
            return []

        candidates: list[dict] = []
        chunk_text = {int(item["chunk_index"]): item.get("content") or "" for item in selected}
        for item in payload.get("entities", []):
            candidate = self._llm_entity_candidate(item, chunk_text, formal_entities, known_aliases)
            if candidate:
                candidates.append(candidate)
        for item in payload.get("relations", []):
            candidate = self._llm_relation_candidate(item, chunk_text, formal_relations)
            if candidate:
                candidates.append(candidate)
        return candidates

    def _find_domain_terms(self, text: str) -> list[dict]:
        results: list[dict] = []
        for entry in self._DOMAIN_TERMS:
            for alias in entry["aliases"]:
                for match in self._find_alias_positions(text, alias):
                    results.append(
                        {
                            "name": entry["name"],
                            "entity_type": entry["entity_type"],
                            "confidence": entry["confidence"],
                            "reason": entry["reason"],
                            "matched_text": alias,
                            "start": match,
                        }
                    )
        return results

    def _find_generic_terms(self, text: str) -> list[dict]:
        results: list[dict] = []
        for match in self._CAPITALIZED_TERM.finditer(text):
            name = self._clean_generic_name(match.group())
            lower = name.lower()
            if lower in self._NOISE_TERMS or len(name) < 4:
                continue
            if self._is_generic_english_noise(name):
                continue
            if not self._has_generic_hint(name):
                continue
            entity_type = self._classify_generic_term(lower)
            if self._is_typed_candidate_noise(entity_type, name):
                continue
            results.append(
                {
                    "name": name,
                    "entity_type": entity_type,
                    "confidence": 58,
                    "reason": "该术语符合数字人文工具、模型或数据框架的命名特征，需要进一步确认。",
                    "matched_text": name,
                    "start": match.start(),
                }
            )
        return results

    def _find_place_instances(self, text: str) -> list[dict]:
        results: list[dict] = []
        for entry in self._PLACE_TERMS:
            for alias in entry["aliases"]:
                for start in self._find_alias_positions(text, alias):
                    results.append(
                        {
                            "name": entry["name"],
                            "entity_type": "place",
                            "confidence": entry["confidence"],
                            "reason": f"“{entry['name']}”是文献中出现的具体地点，应作为“地点”的实例节点候选。",
                            "matched_text": alias,
                            "start": start,
                            "extractor": "place_seed_mining",
                        }
                    )

        for entry in self._INSTANCE_TERMS:
            for alias in entry["aliases"]:
                for start in self._find_alias_positions(text, alias):
                    entity_type = entry["entity_type"]
                    parent_type, parent_name = self._instance_parent(entity_type)
                    results.append(
                        {
                            "name": entry["name"],
                            "entity_type": entity_type,
                            "confidence": entry["confidence"],
                            "reason": f"“{entry['name']}”是文献中出现的具体{self._instance_label(entity_type)}，应作为“{parent_name}”的实例节点候选。",
                            "matched_text": alias,
                            "start": start,
                            "extractor": f"{entity_type}_seed_mining",
                            "broader_type": parent_type,
                            "broader_name": parent_name,
                        }
                    )

        for match in self._WORK_TITLE.finditer(text):
            title = match.group(1).strip()
            if self._is_work_noise(title):
                continue
            parent_type, parent_name = self._instance_parent("work")
            results.append(
                {
                    "name": title,
                    "entity_type": "work",
                    "confidence": 72,
                    "reason": f"《{title}》符合作品或文献题名形式，可作为“{parent_name}”的实例候选。",
                    "matched_text": match.group(0),
                    "start": match.start(),
                    "extractor": "work_title_mining",
                    "broader_type": parent_type,
                    "broader_name": parent_name,
                }
            )

        for match in self._ORG_SUFFIX_TERM.finditer(text):
            name = match.group().strip()
            if self._is_organization_noise(name):
                continue
            parent_type, parent_name = self._instance_parent("organization")
            results.append(
                {
                    "name": name,
                    "entity_type": "organization",
                    "confidence": 68,
                    "reason": f"“{name}”符合机构名称形式，可作为“{parent_name}”的实例候选。",
                    "matched_text": name,
                    "start": match.start(),
                    "extractor": "organization_suffix_mining",
                    "broader_type": parent_type,
                    "broader_name": parent_name,
                }
            )

        return results

    def _instance_relation_candidate(
        self,
        entity_candidate: dict,
        text: str,
        formal_relations: set[tuple],
    ) -> dict | None:
        relation_type = "instance_of"
        source_type = entity_candidate.get("entity_type")
        source_name = entity_candidate.get("name")
        target_type, target_name = self._instance_parent(str(source_type or ""))
        key = (
            entity_candidate.get("chunk_index"),
            relation_type,
            source_type,
            self._norm(source_name or ""),
            target_type,
            self._norm(target_name),
        )
        if key in formal_relations:
            return None
        candidate_pos = int(entity_candidate.get("metadata", {}).get("first_position") or 0)
        matched = str(entity_candidate.get("metadata", {}).get("matched_text") or source_name or "")
        return {
            "candidate_type": "relation",
            "status": "pending",
            "source": "instance_mining",
            "chunk_index": entity_candidate.get("chunk_index"),
            "relation_type": relation_type,
            "source_type": source_type,
            "source_name": source_name,
            "target_type": target_type,
            "target_name": target_name,
            "confidence": entity_candidate.get("confidence", 60),
            "evidence_text": self._evidence(text, candidate_pos, matched),
            "reason": f"把具体{self._instance_label(str(source_type or ''))}实例连接回概念层“{target_name}”，用于形成“类-实例”层级。",
            "metadata": {
                "extractor": "instance_relation_mining",
                "broader_type": target_type,
                "broader_name": target_name,
            },
        }

    def _candidate_relation(
        self,
        entity_candidate: dict,
        mention: dict,
        text: str,
        formal_relations: set[tuple],
    ) -> dict | None:
        candidate_pos = int(entity_candidate.get("metadata", {}).get("first_position") or 0)
        mention_pos = int(mention.get("first_position") or 0)
        distance = abs(candidate_pos - mention_pos)
        if distance > 420:
            return None

        source_type: str | None = None
        source_name: str | None = None
        target_type: str | None = None
        target_name: str | None = None
        relation_type: str | None = None

        candidate_type = entity_candidate.get("entity_type")
        mention_type = mention.get("entity_type")
        if candidate_type in {"technology", "tool"} and mention_type in {"method", "method_family"}:
            source_type = mention_type
            source_name = mention.get("name")
            target_type = candidate_type
            target_name = entity_candidate.get("name")
            relation_type = "uses_technology" if candidate_type == "technology" else "uses_tool"
        elif candidate_type == "theory" and mention_type in {"method", "method_family"}:
            source_type = candidate_type
            source_name = entity_candidate.get("name")
            target_type = mention_type
            target_name = mention.get("name")
            relation_type = "supports_method"
        elif candidate_type == "method" and mention_type in {"problem", "scenario"}:
            source_type = mention_type
            source_name = mention.get("name")
            target_type = candidate_type
            target_name = entity_candidate.get("name")
            relation_type = "applies_method"
        elif candidate_type in {"place", "person", "organization", "work", "project", "event"} and mention_type in {"scenario", "data_object", "task"}:
            source_type = candidate_type
            source_name = entity_candidate.get("name")
            target_type = mention_type
            target_name = mention.get("name")
            relation_type = "related_to"

        if not relation_type:
            return None

        key = (
            entity_candidate.get("chunk_index"),
            relation_type,
            source_type,
            self._norm(source_name or ""),
            target_type,
            self._norm(target_name or ""),
        )
        if key in formal_relations:
            return None

        return {
            "candidate_type": "relation",
            "status": "pending",
            "source": "cooccurrence_inference",
            "chunk_index": entity_candidate.get("chunk_index"),
            "relation_type": relation_type,
            "source_type": source_type,
            "source_name": source_name,
            "target_type": target_type,
            "target_name": target_name,
            "confidence": max(52, min(72, 74 - distance // 35)),
            "evidence_text": self._span_evidence(text, candidate_pos, mention_pos),
            "reason": "候选实体与已识别实体在同一证据片段中近距离出现，先作为关系候选保留。",
            "metadata": {
                "distance": distance,
                "extractor": "cooccurrence_inference",
            },
        }

    def _select_llm_chunks(self, chunks: list[dict], candidates: list[dict]) -> list[dict]:
        candidate_count: dict[int, int] = defaultdict(int)
        for item in candidates:
            candidate_count[int(item.get("chunk_index") or 0)] += 1
        ordered = sorted(
            chunks,
            key=lambda chunk: (candidate_count[int(chunk.get("chunk_index") or 0)], len(chunk.get("content") or "")),
            reverse=True,
        )
        selected = []
        for chunk in ordered:
            content = (chunk.get("content") or "").strip()
            if len(content) < 120:
                continue
            selected.append({**chunk, "content": content[:1600]})
            if len(selected) >= max(1, settings.HYBRID_EXTRACTION_MAX_LLM_CHUNKS):
                break
        return selected

    def _llm_system_prompt(self) -> str:
        return (
            "你是数字人文知识抽取助手。只根据给定文本抽取候选实体和候选关系，"
            "不要编造。输出严格 JSON，不能有解释文字。实体类型只能从 "
            f"{sorted(ENTITY_TYPES)} 中选择；关系类型只能从 {sorted(RELATION_TYPES)} 中选择。"
        )

    def _llm_user_prompt(self, chunks: list[dict]) -> str:
        content = "\n\n".join(
            f"[chunk_index={chunk['chunk_index']}]\n{chunk.get('content') or ''}" for chunk in chunks
        )
        return (
            "请抽取规则词表可能遗漏、但对数字人文工具选型/知识图谱有价值的候选项。"
            "每个候选必须给出 chunk_index、confidence(0-100)、evidence。"
            "JSON 格式："
            '{"entities":[{"chunk_index":0,"entity_type":"method","name":"...","confidence":70,'
            '"evidence":"...","reason":"..."}],'
            '"relations":[{"chunk_index":0,"relation_type":"uses_tool","source_type":"method",'
            '"source_name":"...","target_type":"tool","target_name":"...","confidence":65,'
            '"evidence":"...","reason":"..."}]}'
            f"\n\n文本：\n{content}"
        )

    def _llm_entity_candidate(
        self,
        item: dict,
        chunk_text: dict[int, str],
        formal_entities: set[tuple[str | None, str]],
        known_aliases: set[str],
    ) -> dict | None:
        entity_type = str(item.get("entity_type") or "").strip()
        name = str(item.get("name") or "").strip()
        chunk_index = int(item.get("chunk_index") or 0)
        if entity_type not in ENTITY_TYPES or not name:
            return None
        if self._should_skip_entity(entity_type, name, known_aliases, formal_entities):
            return None
        evidence = self._safe_evidence(item, chunk_text.get(chunk_index, ""))
        return {
            "candidate_type": "entity",
            "status": "pending",
            "source": "llm_candidate",
            "chunk_index": chunk_index,
            "entity_type": entity_type,
            "name": name[:256],
            "confidence": self._confidence(item.get("confidence"), default=62),
            "evidence_text": evidence,
            "reason": str(item.get("reason") or "外接模型从证据文本中提出的候选实体。")[:500],
            "metadata": {"extractor": "llm_candidate"},
        }

    def _llm_relation_candidate(
        self,
        item: dict,
        chunk_text: dict[int, str],
        formal_relations: set[tuple],
    ) -> dict | None:
        relation_type = str(item.get("relation_type") or "").strip()
        chunk_index = int(item.get("chunk_index") or 0)
        source_type = str(item.get("source_type") or "").strip()
        target_type = str(item.get("target_type") or "").strip()
        source_name = str(item.get("source_name") or "").strip()
        target_name = str(item.get("target_name") or "").strip()
        if (
            relation_type not in RELATION_TYPES
            or source_type not in ENTITY_TYPES
            or target_type not in ENTITY_TYPES
            or not source_name
            or not target_name
        ):
            return None
        key = (
            chunk_index,
            relation_type,
            source_type,
            self._norm(source_name),
            target_type,
            self._norm(target_name),
        )
        if key in formal_relations:
            return None
        return {
            "candidate_type": "relation",
            "status": "pending",
            "source": "llm_candidate",
            "chunk_index": chunk_index,
            "relation_type": relation_type,
            "source_type": source_type,
            "source_name": source_name[:256],
            "target_type": target_type,
            "target_name": target_name[:256],
            "confidence": self._confidence(item.get("confidence"), default=58),
            "evidence_text": self._safe_evidence(item, chunk_text.get(chunk_index, "")),
            "reason": str(item.get("reason") or "外接模型从证据文本中提出的候选关系。")[:500],
            "metadata": {"extractor": "llm_candidate"},
        }

    def _parse_json_payload(self, content: str) -> dict:
        text = content.strip()
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?", "", text).strip()
            text = re.sub(r"```$", "", text).strip()
        match = re.search(r"\{.*\}", text, flags=re.S)
        if match:
            text = match.group()
        payload = json.loads(text)
        if not isinstance(payload, dict):
            return {}
        return payload

    def _known_aliases(self) -> set[str]:
        aliases: set[str] = set()
        for _entity_type, entry in iter_terms():
            aliases.add(self._norm(str(entry.get("name") or "")))
            for alias in entry.get("aliases") or []:
                aliases.add(self._norm(str(alias)))
        return {item for item in aliases if item}

    def _find_alias_positions(self, text: str, alias: str) -> list[int]:
        if not alias:
            return []
        if re.search(r"[A-Za-z0-9]", alias):
            pattern = rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])"
            return [match.start() for match in re.finditer(pattern, text, flags=re.I)]
        return [match.start() for match in re.finditer(re.escape(alias), text)]

    def _should_skip_entity(
        self,
        entity_type: str,
        name: str,
        known_aliases: set[str],
        formal_entities: set[tuple[str | None, str]],
    ) -> bool:
        normalized = self._norm(name)
        if not normalized or normalized in known_aliases:
            return True
        if (entity_type, normalized) in formal_entities:
            return True
        if re.fullmatch(r"[\d\s.,:;()-]+", name):
            return True
        if entity_type == "place" and self._is_place_noise(name):
            return True
        if entity_type == "work" and self._is_work_noise(name):
            return True
        if entity_type == "organization" and self._is_organization_noise(name):
            return True
        if entity_type in {"technology", "tool", "data_source", "theory", "method"}:
            return self._is_generic_english_noise(name) or self._is_typed_candidate_noise(entity_type, name)
        return False

    def _clean_generic_name(self, value: str) -> str:
        return re.sub(r"\s+", " ", value).strip(" .,:;()[]{}")

    def _has_generic_hint(self, name: str) -> bool:
        lower = name.lower()
        if re.search(
            r"(?<![a-z0-9])(?:iiif|tei|rdf|skos|shacl|wikidata|bert|transformer)(?![a-z0-9])",
            lower,
        ):
            return True
        return any(
            re.search(pattern, lower)
            for pattern in (
                r"\b(?:knowledge|semantic|social|open research|property|citation|historical)\s+graphs?\b",
                r"\b(?:data|conceptual|semantic|metadata|reference|user)\s+models?\b",
                r"\b(?:digital|historical|government|archaeological|commercial|national|state|college)\s+archives?\b",
                r"\b(?:biographical|bibliographic|method|metadata|knowledge|image|text)\s+databases?\b",
                r"\bgazetteers?\b",
                r"\bframeworks?\b",
            )
        )

    def _is_generic_english_noise(self, name: str) -> bool:
        cleaned = self._clean_generic_name(name)
        lower = cleaned.lower()
        if lower in self._GENERIC_EXACT_NOISE:
            return True
        if any(part in lower for part in ("acknowledgment", "copyright", "references", "keywords")):
            return True
        if re.fullmatch(r"[a-z ]+", lower):
            words = lower.split()
            if len(words) <= 2 and any(word in {"model", "graph", "database", "archive", "framework"} for word in words):
                return True
        return False

    def _is_typed_candidate_noise(self, entity_type: str, name: str) -> bool:
        cleaned = self._clean_generic_name(name)
        lower = cleaned.lower()
        if entity_type in {"technology", "tool", "method", "theory"} and self._looks_like_english_person_name(cleaned):
            return True
        if entity_type == "data_source" and re.search(r"[A-Za-z]", cleaned):
            return not self._looks_like_specific_data_source(cleaned)
        return False

    def _looks_like_english_person_name(self, name: str) -> bool:
        if not re.fullmatch(r"[A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2}", name):
            return False
        return not self._has_generic_hint(name)

    def _looks_like_specific_data_source(self, name: str) -> bool:
        lower = name.lower()
        return any(
            re.search(pattern, lower)
            for pattern in (
                r"\b(?:china|chinese|biographical|bibliographic|historical|image|text|method|metadata|hierarchical)\s+databases?$",
                r"\b(?:national|state|college|historical|government|archaeological|digital|greek)\s+archives?$",
                r"\bgazetteers?$",
            )
        )

    def _clean_place_name(self, value: str) -> str:
        value = re.sub(r"^[的和与及在于从由对把将以到]+", "", value.strip())
        return value[-12:]

    def _is_place_noise(self, name: str) -> bool:
        if len(name) < 2 or len(name) > 12:
            return True
        return any(noise in name for noise in self._PLACE_NOISE)

    def _is_work_noise(self, name: str) -> bool:
        if len(name) < 2 or len(name) > 36:
            return True
        return any(noise in name for noise in self._WORK_NOISE) and len(name) > 10

    def _is_organization_noise(self, name: str) -> bool:
        if len(name) < 4 or len(name) > 28:
            return True
        return any(noise == name or name.endswith(noise) for noise in self._ORG_NOISE)

    def _instance_parent(self, entity_type: str) -> tuple[str, str]:
        return self._INSTANCE_PARENTS.get(entity_type, ("data_object", "研究对象"))

    def _instance_label(self, entity_type: str) -> str:
        return {
            "place": "地点",
            "person": "人物",
            "organization": "机构",
            "work": "作品",
            "project": "项目",
            "event": "事件",
        }.get(entity_type, "实例")

    def _classify_generic_term(self, lower: str) -> str:
        if "tool" in lower or "platform" in lower:
            return "tool"
        if "ontology" in lower or "data model" in lower or "rdf" in lower:
            return "theory"
        if "database" in lower or "archive" in lower or "gazetteer" in lower:
            return "data_source"
        return "technology"

    def _safe_evidence(self, item: dict, text: str) -> str:
        evidence = str(item.get("evidence") or item.get("evidence_text") or "").strip()
        if evidence:
            return evidence[:800]
        name = str(item.get("name") or item.get("source_name") or item.get("target_name") or "").strip()
        index = text.lower().find(name.lower()) if name else -1
        if index >= 0:
            return self._evidence(text, index, name)
        return text[:500].strip()

    def _evidence(self, text: str, start: int, matched: str) -> str:
        end = start + len(matched)
        return text[max(0, start - 120) : min(len(text), end + 240)].strip()

    def _span_evidence(self, text: str, first: int, second: int) -> str:
        start = max(0, min(first, second) - 120)
        end = min(len(text), max(first, second) + 260)
        return text[start:end].strip()

    def _dedupe_candidates(self, candidates: list[dict]) -> list[dict]:
        merged: dict[tuple, dict] = {}
        for item in candidates:
            if item.get("candidate_type") == "entity":
                key = (
                    "entity",
                    item.get("chunk_index"),
                    item.get("entity_type"),
                    self._norm(item.get("name") or ""),
                )
            else:
                key = (
                    "relation",
                    item.get("chunk_index"),
                    item.get("relation_type"),
                    item.get("source_type"),
                    self._norm(item.get("source_name") or ""),
                    item.get("target_type"),
                    self._norm(item.get("target_name") or ""),
                )
            existing = merged.get(key)
            if not existing or int(item.get("confidence") or 0) > int(existing.get("confidence") or 0):
                merged[key] = item
        return sorted(
            merged.values(),
            key=lambda item: (int(item.get("confidence") or 0), item.get("candidate_type") == "entity"),
            reverse=True,
        )

    def _confidence(self, value: Any, default: int) -> int:
        try:
            return max(0, min(100, int(value)))
        except (TypeError, ValueError):
            return default

    def _norm(self, value: str) -> str:
        return re.sub(r"\s+", " ", value).strip().lower()


hybrid_extraction_service = HybridExtractionService()

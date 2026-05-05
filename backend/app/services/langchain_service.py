"""
LangChain 占位服务。

当前阶段不调用真实大模型，只提供占位方法和架构骨架。
后续可在此接入：
- LangChain PDF/Document Loaders (PyMuPDF, Unstructured, pdfplumber)
- RecursiveCharacterTextSplitter
- OpenAIEmbeddings / HuggingFaceEmbeddings
- LLMChain / LCEL (知识抽取 Prompt)
- PGVector / Chroma (向量存储)
"""
from __future__ import annotations

from loguru import logger


class LangChainService:
    def __init__(self) -> None:
        self._loader = None
        self._splitter = None
        self._embeddings = None

    # ------------------------------------------------------------------
    # 文档加载占位（后续接入 PyMuPDF Loader / Unstructured）
    # ------------------------------------------------------------------
    async def load_document_placeholder(self, file_path: str) -> list[dict]:
        """
        占位：加载文档，返回页面文本列表。
        后续实现：
            from langchain_community.document_loaders import PyMuPDFLoader
            loader = PyMuPDFLoader(file_path)
            return loader.load()
        """
        logger.info(f"[占位] load_document: {file_path}")
        return [{"page_content": "", "metadata": {"source": file_path, "page": 0}}]

    # ------------------------------------------------------------------
    # 文本切片占位（后续接入 RecursiveCharacterTextSplitter）
    # ------------------------------------------------------------------
    async def split_text_placeholder(self, text: str, chunk_size: int = 512, chunk_overlap: int = 64) -> list[str]:
        """
        占位：文本切片。
        后续实现：
            from langchain.text_splitter import RecursiveCharacterTextSplitter
            splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
            return splitter.split_text(text)
        """
        logger.info(f"[占位] split_text: len={len(text)} chunk_size={chunk_size}")
        if not text:
            return []
        return [text[i:i + chunk_size] for i in range(0, len(text), chunk_size - chunk_overlap)]

    # ------------------------------------------------------------------
    # 元数据抽取占位（后续接入 LLMChain + Prompt）
    # ------------------------------------------------------------------
    async def extract_metadata_placeholder(self, text: str) -> dict:
        """
        占位：从文本中抽取元数据（标题、作者、关键词、摘要等）。
        后续实现：
            from langchain.chains import LLMChain
            from langchain.prompts import PromptTemplate
            chain = LLMChain(llm=llm, prompt=metadata_extraction_prompt)
            return chain.run(text=text)
        """
        logger.info("[占位] extract_metadata")
        return {
            "title": None,
            "authors": [],
            "keywords": [],
            "abstract": None,
            "note": "元数据抽取功能待实现（占位）",
        }

    # ------------------------------------------------------------------
    # 知识抽取占位（后续接入 NLP / LLM 抽取管道）
    # ------------------------------------------------------------------
    async def extract_knowledge_placeholder(self, text: str) -> dict:
        """
        占位：从文献文本中抽取知识实体。
        后续抽取目标：
        - ResearchQuestion（研究问题）
        - Scenario（研究场景）
        - Theory（理论）
        - Method（方法）
        - Technology（技术）
        - Tool（工具）
        - DataObject（数据对象）
        - Project（项目案例）
        - Evidence（文献依据）
        """
        logger.info("[占位] extract_knowledge")
        return {
            "research_questions": [],
            "scenarios": [],
            "theories": [],
            "methods": [],
            "technologies": [],
            "tools": [],
            "data_objects": [],
            "projects": [],
            "evidences": [],
            "note": "知识抽取功能待实现（占位）",
        }

    # ------------------------------------------------------------------
    # Embedding 占位（后续接入 OpenAIEmbeddings / HuggingFaceEmbeddings）
    # ------------------------------------------------------------------
    async def embed_texts_placeholder(self, texts: list[str]) -> list[list[float]]:
        """
        占位：文本向量化。
        后续实现：
            from langchain_openai import OpenAIEmbeddings
            embeddings = OpenAIEmbeddings()
            return embeddings.embed_documents(texts)
        """
        logger.info(f"[占位] embed_texts: count={len(texts)}")
        return [[0.0] * 1536 for _ in texts]


langchain_service = LangChainService()

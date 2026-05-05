"""
文档解析后台任务模块（预留）。

后续可在此接入 Celery / ARQ / FastAPI BackgroundTasks 任务队列。

任务类型：
- parse_text:          提取文本内容（PyMuPDF / Unstructured / pdfplumber）
- extract_metadata:    抽取元数据（LLMChain）
- chunking:            文本切片（RecursiveCharacterTextSplitter）
- embedding:           向量化（OpenAIEmbeddings / HuggingFaceEmbeddings）
- knowledge_extraction: 知识实体抽取
"""
from loguru import logger


async def run_parse_text_task(document_id: str) -> None:
    """占位：文本提取任务"""
    logger.info(f"[占位任务] run_parse_text_task: document_id={document_id}")


async def run_extract_metadata_task(document_id: str) -> None:
    """占位：元数据抽取任务"""
    logger.info(f"[占位任务] run_extract_metadata_task: document_id={document_id}")


async def run_chunking_task(document_id: str) -> None:
    """占位：文本切片任务"""
    logger.info(f"[占位任务] run_chunking_task: document_id={document_id}")


async def run_embedding_task(document_id: str) -> None:
    """占位：向量化任务"""
    logger.info(f"[占位任务] run_embedding_task: document_id={document_id}")


async def run_knowledge_extraction_task(document_id: str) -> None:
    """占位：知识抽取任务"""
    logger.info(f"[占位任务] run_knowledge_extraction_task: document_id={document_id}")

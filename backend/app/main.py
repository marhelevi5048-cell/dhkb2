import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.core.config import settings
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info(f"启动 {settings.APP_NAME} ...")

    # 确保日志目录存在
    os.makedirs("logs", exist_ok=True)

    # 初始化 MinIO bucket
    try:
        from app.services.minio_service import minio_service
        await minio_service.ensure_bucket()
        logger.info("MinIO bucket 初始化完成")
    except Exception as e:
        logger.warning(f"MinIO 初始化警告（服务可能尚未就绪）: {e}")

    if settings.LOCAL_EMBEDDING_BACKEND.lower() != "hash" and settings.LOCAL_EMBEDDING_MODEL:
        asyncio.create_task(_warm_vector_cache())

    logger.info(f"{settings.APP_NAME} 启动完成")
    yield

    logger.info(f"{settings.APP_NAME} 正在关闭...")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description="数字人文技术与工具知识库 API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.is_development else ["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 注册路由
    from app.api.v1 import router as v1_router
    app.include_router(v1_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()


async def _warm_vector_cache() -> None:
    try:
        from app.db.session import AsyncSessionLocal
        from app.services.local_vector_service import local_vector_service
        from app.services.vector_cache_service import vector_chunk_cache_service

        local_vector_service.embed_dense("数字人文知识图谱向量检索预热")
        async with AsyncSessionLocal() as db:
            await vector_chunk_cache_service.ensure_loaded(db, version=local_vector_service.dense_version())
    except Exception as exc:
        logger.warning(f"内存向量缓存预热失败，将在首次查询时重试：{exc}")

from fastapi import APIRouter

from app.api.v1.documents import router as documents_router
from app.api.v1.files import router as files_router
from app.api.v1.health import router as health_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.parsing import router as parsing_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.system import router as system_router

router = APIRouter()

router.include_router(health_router, tags=["健康检查"])
router.include_router(documents_router, prefix="/documents", tags=["文献管理"])
router.include_router(files_router, prefix="/files", tags=["文件管理"])
router.include_router(parsing_router, tags=["解析任务"])
router.include_router(knowledge_router, prefix="/knowledge", tags=["知识抽取与推荐"])
router.include_router(recommendations_router, prefix="/recommendations", tags=["工具推荐"])
router.include_router(system_router, prefix="/system", tags=["系统配置"])

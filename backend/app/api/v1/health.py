from fastapi import APIRouter
from app.core.config import settings
from app.db.session import check_db_connection
from app.services.minio_service import minio_service
from app.schemas.common import ApiResponse
from app.services.llm_config_service import llm_config_service

router = APIRouter()


@router.get("/health")
async def health_check():
    db_ok = await check_db_connection()
    minio_ok = await minio_service.check_connection()
    status = "ok" if (db_ok and minio_ok) else "degraded"
    llm = llm_config_service.read_config()
    return ApiResponse.ok({
        "status": status,
        "app": settings.APP_NAME,
        "env": settings.APP_ENV,
        "database": "connected" if db_ok else "disconnected",
        "minio": "connected" if minio_ok else "disconnected",
        "llm": llm.model_dump(),
    })

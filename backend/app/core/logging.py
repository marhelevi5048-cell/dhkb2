import sys
from loguru import logger
from app.core.config import settings


def setup_logging() -> None:
    logger.remove()

    log_level = "DEBUG" if settings.is_development else "INFO"
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss.SSS}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    logger.add(
        sys.stdout,
        format=log_format,
        level=log_level,
        colorize=True,
        enqueue=True,
    )

    logger.add(
        "logs/app.log",
        format=log_format,
        level="INFO",
        rotation="10 MB",
        retention="30 days",
        compression="gz",
        enqueue=True,
    )

    logger.info(
        f"日志系统初始化完成 | 应用: {settings.APP_NAME} | 环境: {settings.APP_ENV}"
    )

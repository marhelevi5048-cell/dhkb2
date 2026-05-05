from loguru import logger

from app.db.session import engine
from app.db.base import Base


async def init_db() -> None:
    """
    开发环境可用此函数直接建表（不使用 Alembic）。
    生产环境请使用 alembic upgrade head。
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("数据库表初始化完成")

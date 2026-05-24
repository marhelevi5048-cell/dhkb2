from functools import lru_cache
from typing import Optional

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 应用基础配置
    APP_NAME: str = "数字人文技术与工具知识库"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # 数据库配置
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "dh_kb"
    POSTGRES_USER: str = "dh_user"
    POSTGRES_PASSWORD: str = "dh_password"
    DATABASE_URL: Optional[str] = None

    @model_validator(mode="after")
    def assemble_database_url(self) -> "Settings":
        if not self.DATABASE_URL:
            self.DATABASE_URL = (
                f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
                f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
            )
        return self

    # MinIO 配置
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET_DOCUMENTS: str = "dh-documents"
    MINIO_SECURE: bool = False
    MINIO_PRESIGNED_EXPIRE_SECONDS: int = 3600

    # 上传限制
    MAX_UPLOAD_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: str = "pdf,doc,docx,txt,md"

    # LangChain / OpenAI（可选）
    LANGCHAIN_TRACING_V2: Optional[bool] = None
    LANGCHAIN_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None

    # 外接大模型（可选）
    # 默认采用 OpenAI-compatible Chat Completions 接口。
    LLM_PROVIDER: str = "none"
    LLM_API_KEY: Optional[str] = None
    LLM_BASE_URL: Optional[str] = None
    LLM_MODEL: Optional[str] = None
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 4096
    LLM_THINKING: Optional[str] = None
    LLM_REASONING_EFFORT: Optional[str] = None

    # 兼容旧 DeepSeek 配置项。
    DEEPSEEK_API_KEY: Optional[str] = None
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-v4-flash"
    DEEPSEEK_TEMPERATURE: float = 0.2
    DEEPSEEK_MAX_TOKENS: int = 4096
    DEEPSEEK_THINKING: Optional[str] = None
    DEEPSEEK_REASONING_EFFORT: Optional[str] = None

    # 本地向量检索（可选，不需要外部 API key）
    # 默认使用内置 hash 稀疏向量；如果安装 sentence-transformers 并配置模型，
    # 可以切换为本地中文 embedding 模型。
    LOCAL_EMBEDDING_BACKEND: str = "hash"
    LOCAL_EMBEDDING_MODEL: Optional[str] = None
    LOCAL_EMBEDDING_MAX_CHARS: int = 1600

    # 混合知识抽取：默认启用本地候选发现；大模型候选抽取默认关闭，
    # 避免解析文献时因为外部接口慢或失败而阻塞入库。
    HYBRID_EXTRACTION_ENABLED: bool = True
    HYBRID_EXTRACTION_LLM_ENABLED: bool = False
    HYBRID_EXTRACTION_MAX_LLM_CHUNKS: int = 3

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {ext.strip().lower() for ext in self.ALLOWED_EXTENSIONS.split(",")}

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def is_development(self) -> bool:
        return self.APP_ENV.lower() == "development"

    @property
    def llm_enabled(self) -> bool:
        return self.LLM_PROVIDER.lower() != "none"

    @property
    def llm_api_key(self) -> str | None:
        if self.LLM_API_KEY:
            return self.LLM_API_KEY
        if self.LLM_PROVIDER.lower() == "deepseek":
            return self.DEEPSEEK_API_KEY
        return None

    @property
    def llm_configured(self) -> bool:
        return self.llm_enabled and bool(self.llm_api_key)

    @property
    def llm_base_url(self) -> str | None:
        if self.LLM_BASE_URL:
            return self.LLM_BASE_URL
        if self.LLM_PROVIDER.lower() == "deepseek":
            return self.DEEPSEEK_BASE_URL
        return None

    @property
    def llm_model(self) -> str | None:
        if self.LLM_MODEL:
            return self.LLM_MODEL
        if self.LLM_PROVIDER.lower() == "deepseek":
            return self.DEEPSEEK_MODEL
        return None


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

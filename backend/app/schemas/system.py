from pydantic import BaseModel, Field


class LlmConfigRead(BaseModel):
    provider: str = "none"
    enabled: bool = False
    configured: bool = False
    masked_api_key: str | None = None
    base_url: str | None = None
    model: str | None = None
    temperature: float = 0.2
    max_tokens: int = 4096
    thinking: str | None = None
    reasoning_effort: str | None = None


class LlmConfigUpdate(BaseModel):
    provider: str = Field(default="deepseek", max_length=32)
    api_key: str | None = Field(default=None, max_length=300)
    base_url: str = Field(default="https://api.deepseek.com", max_length=300)
    model: str = Field(default="deepseek-v4-flash", max_length=100)
    temperature: float = Field(default=0.2, ge=0, le=2)
    max_tokens: int = Field(default=4096, ge=256, le=32768)
    thinking: str | None = Field(default=None, max_length=32)
    reasoning_effort: str | None = Field(default=None, max_length=32)


class LlmConnectionTestRequest(LlmConfigUpdate):
    pass


class LlmConnectionTestResult(BaseModel):
    ok: bool
    message: str
    provider: str
    model: str | None = None

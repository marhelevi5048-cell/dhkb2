from __future__ import annotations

from pathlib import Path

from app.core.config import settings
from app.schemas.system import LlmConfigRead, LlmConfigUpdate
from app.services.llm_client_service import LlmChatConfig, llm_client_service


PROVIDER_PRESETS: dict[str, dict[str, str]] = {
    "deepseek": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-v4-flash",
    },
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "model": "gpt-4o-mini",
    },
    "claude": {
        "base_url": "https://api.anthropic.com/v1",
        "model": "claude-sonnet-4-5",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-2.5-flash",
    },
    "qwen": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "model": "qwen-plus",
    },
    "kimi": {
        "base_url": "https://api.moonshot.cn/v1",
        "model": "kimi-latest",
    },
    "openai_compatible": {
        "base_url": "",
        "model": "",
    },
}


class LlmConfigService:
    """Manage local LLM provider settings without exposing secrets to the frontend."""

    def __init__(self) -> None:
        self.backend_root = Path(__file__).resolve().parents[2]
        self.env_path = self.backend_root / ".env"

    def read_config(self) -> LlmConfigRead:
        provider = settings.LLM_PROVIDER.lower()
        api_key = settings.llm_api_key if settings.llm_enabled else None
        preset = PROVIDER_PRESETS.get(provider, PROVIDER_PRESETS["openai_compatible"])
        return LlmConfigRead(
            provider=settings.LLM_PROVIDER,
            enabled=settings.llm_enabled,
            configured=settings.llm_configured,
            masked_api_key=self._mask_key(api_key),
            base_url=settings.llm_base_url or preset.get("base_url") or None,
            model=settings.llm_model or preset.get("model") or None,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
            thinking=settings.LLM_THINKING,
            reasoning_effort=settings.LLM_REASONING_EFFORT,
        )

    def save_config(self, payload: LlmConfigUpdate) -> LlmConfigRead:
        provider = payload.provider.lower().strip() or "none"
        values: dict[str, str | None] = {"LLM_PROVIDER": provider}

        if provider != "none":
            values.update(
                {
                    "LLM_BASE_URL": payload.base_url.strip(),
                    "LLM_MODEL": payload.model.strip(),
                    "LLM_TEMPERATURE": str(payload.temperature),
                    "LLM_MAX_TOKENS": str(payload.max_tokens),
                    "LLM_THINKING": payload.thinking or None,
                    "LLM_REASONING_EFFORT": payload.reasoning_effort or None,
                }
            )
            if payload.api_key and payload.api_key.strip():
                values["LLM_API_KEY"] = payload.api_key.strip()
        else:
            values.update(
                {
                    "LLM_BASE_URL": None,
                    "LLM_MODEL": None,
                    "LLM_THINKING": None,
                    "LLM_REASONING_EFFORT": None,
                }
            )

        self._write_env_values(values)
        self._apply_runtime_values(payload)
        return self.read_config()

    async def test_connection(self, payload: LlmConfigUpdate) -> tuple[bool, str]:
        provider = payload.provider.lower().strip()
        if provider == "none":
            return False, "请先选择一个模型服务。"

        api_key = (payload.api_key or settings.llm_api_key or "").strip()
        if not api_key:
            return False, "请先填写 API Key。"

        preset = PROVIDER_PRESETS.get(provider, PROVIDER_PRESETS["openai_compatible"])
        base_url = (payload.base_url or settings.llm_base_url or preset.get("base_url") or "").rstrip("/")
        model = payload.model or settings.llm_model or preset.get("model")
        if not base_url or not model:
            return False, "请填写 Base URL 和模型名。"
        try:
            content = await llm_client_service.chat(
                system_prompt="你是连接测试助手。",
                user_prompt="请只回复 OK。",
                max_tokens=32,
                config=LlmChatConfig(
                    provider=provider,
                    api_key=api_key,
                    base_url=base_url,
                    model=model,
                    temperature=payload.temperature,
                    max_tokens=min(payload.max_tokens, 512),
                    thinking=payload.thinking,
                    reasoning_effort=payload.reasoning_effort,
                ),
            )
            if not content:
                return False, "接口有响应，但没有返回可读内容。"
            return True, "连接成功，模型服务已能返回结果。"
        except Exception as exc:
            return False, f"连接失败：{exc}"

    def _write_env_values(self, values: dict[str, str | None]) -> None:
        existing = self.env_path.read_text(encoding="utf-8").splitlines() if self.env_path.exists() else []
        seen: set[str] = set()
        lines: list[str] = []

        for line in existing:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or "=" not in stripped:
                lines.append(line)
                continue
            key = stripped.split("=", 1)[0].strip()
            if key in values:
                seen.add(key)
                value = values[key]
                if value is not None:
                    lines.append(f"{key}={value}")
                continue
            lines.append(line)

        missing = [key for key in values if key not in seen and values[key] is not None]
        if missing:
            if lines and lines[-1].strip():
                lines.append("")
            lines.append("# 外接大模型")
            for key in missing:
                lines.append(f"{key}={values[key]}")

        self.env_path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")

    def _apply_runtime_values(self, payload: LlmConfigUpdate) -> None:
        settings.LLM_PROVIDER = payload.provider.lower().strip() or "none"
        if settings.LLM_PROVIDER != "none":
            if payload.api_key and payload.api_key.strip():
                settings.LLM_API_KEY = payload.api_key.strip()
            settings.LLM_BASE_URL = payload.base_url.strip()
            settings.LLM_MODEL = payload.model.strip()
            settings.LLM_TEMPERATURE = payload.temperature
            settings.LLM_MAX_TOKENS = payload.max_tokens
            settings.LLM_THINKING = payload.thinking or None
            settings.LLM_REASONING_EFFORT = payload.reasoning_effort or None

    def _mask_key(self, api_key: str | None) -> str | None:
        if not api_key:
            return None
        if len(api_key) <= 10:
            return "***"
        return f"{api_key[:6]}...{api_key[-4:]}"

llm_config_service = LlmConfigService()

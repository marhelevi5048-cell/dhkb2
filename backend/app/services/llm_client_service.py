from __future__ import annotations

import json
from collections.abc import AsyncIterator
from dataclasses import dataclass

import httpx
from loguru import logger

from app.core.config import settings


@dataclass
class LlmChatConfig:
    provider: str
    api_key: str
    base_url: str
    model: str
    temperature: float = 0.2
    max_tokens: int = 4096
    thinking: str | None = None
    reasoning_effort: str | None = None


class LlmClientService:
    """Small LLM client used by configuration testing and report generation."""

    def current_config(self) -> LlmChatConfig | None:
        if not settings.llm_configured:
            return None
        api_key = settings.llm_api_key
        base_url = settings.llm_base_url
        model = settings.llm_model
        if not api_key or not base_url or not model:
            return None
        return LlmChatConfig(
            provider=settings.LLM_PROVIDER.lower(),
            api_key=api_key,
            base_url=base_url.rstrip("/"),
            model=model,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
            thinking=settings.LLM_THINKING,
            reasoning_effort=settings.LLM_REASONING_EFFORT,
        )

    async def chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        config: LlmChatConfig | None = None,
        max_tokens: int | None = None,
    ) -> str:
        llm_config = config or self.current_config()
        if not llm_config:
            raise RuntimeError("外接模型还没有配置完成。")

        if llm_config.provider == "claude":
            return await self._chat_claude(system_prompt, user_prompt, llm_config, max_tokens=max_tokens)
        return await self._chat_openai_compatible(system_prompt, user_prompt, llm_config, max_tokens=max_tokens)

    async def stream_chat(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        config: LlmChatConfig | None = None,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        llm_config = config or self.current_config()
        if not llm_config:
            raise RuntimeError("外接模型还没有配置完成。")

        if llm_config.provider == "claude":
            async for chunk in self._stream_claude(system_prompt, user_prompt, llm_config, max_tokens=max_tokens):
                yield chunk
            return

        async for chunk in self._stream_openai_compatible(system_prompt, user_prompt, llm_config, max_tokens=max_tokens):
            yield chunk

    async def _chat_openai_compatible(
        self,
        system_prompt: str,
        user_prompt: str,
        config: LlmChatConfig,
        *,
        max_tokens: int | None = None,
    ) -> str:
        body: dict = {
            "model": config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": config.temperature,
            "max_tokens": max_tokens or config.max_tokens,
        }
        if config.thinking:
            body["thinking"] = config.thinking
        if config.reasoning_effort:
            body["reasoning_effort"] = config.reasoning_effort

        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{config.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {config.api_key}",
                    "Content-Type": "application/json",
                },
                json=body,
            )

        if response.status_code >= 400:
            logger.warning("LLM OpenAI-compatible call failed: {}", response.text[:500])
            raise RuntimeError(f"模型服务返回 {response.status_code}：{self._short_error(response)}")

        data = response.json()
        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        if not content:
            raise RuntimeError("模型服务没有返回正文。")
        return str(content).strip()

    async def _stream_openai_compatible(
        self,
        system_prompt: str,
        user_prompt: str,
        config: LlmChatConfig,
        *,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        body: dict = {
            "model": config.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": config.temperature,
            "max_tokens": max_tokens or config.max_tokens,
            "stream": True,
        }
        if config.thinking:
            body["thinking"] = config.thinking
        if config.reasoning_effort:
            body["reasoning_effort"] = config.reasoning_effort

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{config.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {config.api_key}",
                    "Content-Type": "application/json",
                },
                json=body,
            ) as response:
                if response.status_code >= 400:
                    body_bytes = await response.aread()
                    logger.warning("LLM stream call failed: {}", body_bytes[:500])
                    raise RuntimeError(f"模型服务返回 {response.status_code}：{body_bytes.decode(errors='ignore')[:240]}")

                async for line in response.aiter_lines():
                    if not line:
                        continue
                    if not line.startswith("data:"):
                        continue
                    data = line.removeprefix("data:").strip()
                    if data == "[DONE]":
                        break
                    try:
                        event = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    delta = event.get("choices", [{}])[0].get("delta", {})
                    content = delta.get("content") or ""
                    if content:
                        yield str(content)

    async def _chat_claude(
        self,
        system_prompt: str,
        user_prompt: str,
        config: LlmChatConfig,
        *,
        max_tokens: int | None = None,
    ) -> str:
        body = {
            "model": config.model,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
            "temperature": config.temperature,
            "max_tokens": max_tokens or config.max_tokens,
        }
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                f"{config.base_url}/messages",
                headers={
                    "x-api-key": config.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json=body,
            )

        if response.status_code >= 400:
            logger.warning("Claude call failed: {}", response.text[:500])
            raise RuntimeError(f"Claude 返回 {response.status_code}：{self._short_error(response)}")

        data = response.json()
        parts = data.get("content", [])
        text = "\n".join(str(part.get("text", "")) for part in parts if part.get("type") == "text").strip()
        if not text:
            raise RuntimeError("Claude 没有返回正文。")
        return text

    async def _stream_claude(
        self,
        system_prompt: str,
        user_prompt: str,
        config: LlmChatConfig,
        *,
        max_tokens: int | None = None,
    ) -> AsyncIterator[str]:
        body = {
            "model": config.model,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
            "temperature": config.temperature,
            "max_tokens": max_tokens or config.max_tokens,
            "stream": True,
        }
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                f"{config.base_url}/messages",
                headers={
                    "x-api-key": config.api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json=body,
            ) as response:
                if response.status_code >= 400:
                    body_bytes = await response.aread()
                    logger.warning("Claude stream call failed: {}", body_bytes[:500])
                    raise RuntimeError(f"Claude 返回 {response.status_code}：{body_bytes.decode(errors='ignore')[:240]}")

                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    try:
                        event = json.loads(line.removeprefix("data:").strip())
                    except json.JSONDecodeError:
                        continue
                    if event.get("type") != "content_block_delta":
                        continue
                    delta = event.get("delta", {})
                    text = delta.get("text") or ""
                    if text:
                        yield str(text)

    def _short_error(self, response: httpx.Response) -> str:
        try:
            data = response.json()
            message = data.get("error", {}).get("message") or data.get("message")
            if message:
                return str(message)[:240]
        except Exception:
            pass
        return response.text[:240]


llm_client_service = LlmClientService()

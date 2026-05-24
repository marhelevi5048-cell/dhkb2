from fastapi import APIRouter

from app.schemas.common import ApiResponse
from app.schemas.system import (
    LlmConfigRead,
    LlmConfigUpdate,
    LlmConnectionTestRequest,
    LlmConnectionTestResult,
)
from app.services.llm_config_service import llm_config_service

router = APIRouter()


@router.get("/llm-config", response_model=ApiResponse[LlmConfigRead])
async def get_llm_config():
    return ApiResponse.ok(llm_config_service.read_config())


@router.put("/llm-config", response_model=ApiResponse[LlmConfigRead])
async def update_llm_config(payload: LlmConfigUpdate):
    return ApiResponse.ok(llm_config_service.save_config(payload), message="模型配置已保存")


@router.post("/llm-config/test", response_model=ApiResponse[LlmConnectionTestResult])
async def test_llm_config(payload: LlmConnectionTestRequest):
    ok, message = await llm_config_service.test_connection(payload)
    return ApiResponse.ok(
        LlmConnectionTestResult(
            ok=ok,
            message=message,
            provider=payload.provider,
            model=payload.model,
        )
    )

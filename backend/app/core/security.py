"""
安全工具模块。
当前阶段为占位，后续可添加：
- JWT Token 验证
- API Key 认证
- 角色权限控制
"""

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

# 预留 API Key 头部认证
API_KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: str = Security(API_KEY_HEADER)) -> str | None:
    """
    当前阶段不强制校验 API Key，直接放行。
    后续可在此处添加真实认证逻辑。
    """
    return api_key

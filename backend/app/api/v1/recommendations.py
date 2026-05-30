from fastapi import APIRouter

from app.schemas.common import ApiResponse
from app.schemas.tool_recommendation import ToolRecommendationRequest, ToolRecommendationResponse
from app.services.tool_recommendation_service import tool_recommendation_service

router = APIRouter()


@router.post("/tools", response_model=ApiResponse[ToolRecommendationResponse])
async def recommend_tools(request: ToolRecommendationRequest):
    """Return structured Top-K DH tool recommendations with scoring details."""
    return ApiResponse.ok(tool_recommendation_service.recommend(request))

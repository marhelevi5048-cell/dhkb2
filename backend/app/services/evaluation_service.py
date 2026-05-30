from __future__ import annotations

from app.schemas.tool_recommendation import (
    EvaluationComparisonItem,
    EvaluationDimension,
    EvaluationFramework,
)


def get_evaluation_framework() -> EvaluationFramework:
    return EvaluationFramework(
        summary="本系统强调文献依据、证据可追溯、结构化排序和数字人文场景适配，可用于说明与通用大模型建议的差异。",
        dimensions=[
            EvaluationDimension(
                name="任务理解准确性",
                weight=0.20,
                description="是否识别研究对象、数据类型、方法需求和输出需求。",
            ),
            EvaluationDimension(
                name="工具匹配准确性",
                weight=0.25,
                description="推荐工具是否真正适配研究场景、方法和数据对象。",
            ),
            EvaluationDimension(
                name="证据可追溯性",
                weight=0.20,
                description="推荐是否能够回到已上传文献片段或知识库关系。",
            ),
            EvaluationDimension(
                name="推荐解释性",
                weight=0.15,
                description="是否说明推荐理由、适用场景和局限性。",
            ),
            EvaluationDimension(
                name="方案可执行性",
                weight=0.15,
                description="是否能转化为实际研究步骤和工具选择。",
            ),
            EvaluationDimension(
                name="输出稳定性",
                weight=0.05,
                description="同一任务多次运行时，结构和排序是否保持一致。",
            ),
        ],
        comparison_with_general_llm=[
            EvaluationComparisonItem(
                dimension="文献依据",
                this_system="基于已上传文献、知识实体和工具画像生成推荐。",
                general_llm="主要依赖模型内部知识和自然语言生成。",
            ),
            EvaluationComparisonItem(
                dimension="可追溯性",
                this_system="能返回证据片段；没有证据时明确标注证据不足。",
                general_llm="来源经常不稳定，难以直接追溯到本地文献。",
            ),
            EvaluationComparisonItem(
                dimension="推荐结构",
                this_system="返回 Top-K 排序、评分细项、推荐理由和局限性。",
                general_llm="通常是自然语言建议，结构和评分不稳定。",
            ),
            EvaluationComparisonItem(
                dimension="领域适配",
                this_system="围绕数字人文任务、数据对象、方法和工具画像建模。",
                general_llm="覆盖面广，但未必贴合本项目知识库和课程场景。",
            ),
            EvaluationComparisonItem(
                dimension="可复用性",
                this_system="结构化 JSON 输出，便于前端展示、保存和后续评估。",
                general_llm="输出格式容易变化，需要额外解析和校验。",
            ),
            EvaluationComparisonItem(
                dimension="幻觉风险",
                this_system="推荐受内置工具画像和知识库证据约束，风险较低。",
                general_llm="可能给出缺少来源或不适合当前数据的工具建议。",
            ),
        ],
    )

from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Union

from pydantic import BaseModel, Field, field_validator


class MatchType(str, Enum):
    EXACT = "exact"
    CONTAINS = "contains"
    REGEX = "regex"
    CUSTOM = "custom"


class ToolCall(BaseModel):
    name: str = Field(description="工具名称")
    arguments: Dict[str, Any] = Field(
        default_factory=dict, description="工具参数字典"
    )

    model_config = {"extra": "ignore"}


class ToolCallResult(BaseModel):
    tool_calls: List[ToolCall] = Field(
        default_factory=list, description="调用的工具列表"
    )
    raw_output: Optional[str] = Field(default=None, description="原始输出文本")

    model_config = {"extra": "ignore"}


class ParamRule(BaseModel):
    key: str = Field(description="参数键名")
    expected: Any = Field(description="期望值")
    match_type: MatchType = Field(
        default=MatchType.EXACT, description="匹配类型"
    )
    description: Optional[str] = Field(default=None, description="规则描述")

    model_config = {"extra": "ignore"}


class EvalTestCase(BaseModel):
    id: str = Field(description="测试用例唯一标识")
    name: str = Field(description="测试用例名称")
    description: Optional[str] = Field(default=None, description="测试用例描述")
    input_prompt: str = Field(description="输入给智能体的提示词")
    expected_tools: List[str] = Field(
        description="预期调用的工具名称列表", min_length=1
    )
    param_rules: List[ParamRule] = Field(
        default_factory=list, description="参数校验规则"
    )
    context: Dict[str, Any] = Field(
        default_factory=dict, description="额外上下文信息"
    )
    tags: List[str] = Field(default_factory=list, description="标签列表")

    model_config = {"extra": "ignore"}

    @field_validator("expected_tools")
    @classmethod
    def validate_expected_tools_not_empty(cls, v: List[str]) -> List[str]:
        if not v or all(t.strip() == "" for t in v):
            raise ValueError("expected_tools 不能为空列表")
        return [t.strip() for t in v if t.strip()]


class EvaluationResult(BaseModel):
    test_case_id: str = Field(description="测试用例ID")
    test_case_name: str = Field(description="测试用例名称")
    passed: bool = Field(description="是否通过")
    tool_name_matched: bool = Field(description="工具名是否匹配")
    param_matched: bool = Field(description="参数是否匹配")
    actual_tool_calls: List[ToolCall] = Field(description="实际调用的工具列表")
    expected_tools: List[str] = Field(description="预期的工具列表")
    failures: List[str] = Field(
        default_factory=list, description="失败原因列表"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="额外元数据"
    )

    model_config = {"extra": "ignore"}


class EvaluationSummary(BaseModel):
    total: int = Field(description="总测试用例数")
    passed: int = Field(description="通过的用例数")
    failed: int = Field(description="失败的用例数")
    tool_name_matched: int = Field(description="工具名匹配的用例数")
    param_matched: int = Field(description="参数匹配的用例数")
    pass_rate: float = Field(description="通过率")
    tool_name_match_rate: float = Field(description="工具名匹配率")
    param_match_rate: float = Field(description="参数匹配率")
    results: List[EvaluationResult] = Field(
        default_factory=list, description="详细结果列表"
    )
    timestamp: str = Field(description="评估时间戳")

    model_config = {"extra": "ignore"}

import pytest

from agent_tool_eval.models import (
    EvalTestCase,
    MatchType,
    ParamRule,
    ToolCall,
    ToolCallResult,
)


class TestToolCall:
    def test_tool_call_creation(self):
        tc = ToolCall(name="get_weather", arguments={"city": "北京"})
        assert tc.name == "get_weather"
        assert tc.arguments == {"city": "北京"}

    def test_tool_call_default_arguments(self):
        tc = ToolCall(name="search")
        assert tc.arguments == {}


class TestToolCallResult:
    def test_tool_call_result_creation(self):
        tc = ToolCall(name="get_weather", arguments={"city": "北京"})
        result = ToolCallResult(tool_calls=[tc], raw_output="test output")
        assert len(result.tool_calls) == 1
        assert result.tool_calls[0].name == "get_weather"
        assert result.raw_output == "test output"

    def test_tool_call_result_defaults(self):
        result = ToolCallResult()
        assert result.tool_calls == []
        assert result.raw_output is None


class TestParamRule:
    def test_param_rule_creation(self):
        rule = ParamRule(
            key="city",
            expected="北京",
            match_type=MatchType.EXACT,
            description="城市参数",
        )
        assert rule.key == "city"
        assert rule.expected == "北京"
        assert rule.match_type == MatchType.EXACT

    def test_param_rule_default_match_type(self):
        rule = ParamRule(key="query", expected="test")
        assert rule.match_type == MatchType.EXACT


class TestEvalTestCaseModel:
    def test_eval_test_case_creation(self):
        tc = EvalTestCase(
            id="TC001",
            name="天气查询",
            description="测试天气查询工具调用",
            input_prompt="北京天气怎么样？",
            expected_tools=["get_weather"],
            param_rules=[ParamRule(key="city", expected="北京")],
            tags=["weather", "basic"],
        )
        assert tc.id == "TC001"
        assert tc.name == "天气查询"
        assert tc.input_prompt == "北京天气怎么样？"
        assert tc.expected_tools == ["get_weather"]

    def test_eval_test_case_empty_expected_tools_raises_error(self):
        with pytest.raises(ValueError, match="expected_tools"):
            EvalTestCase(
                id="TC001",
                name="测试",
                input_prompt="test",
                expected_tools=[],
            )

    def test_eval_test_case_defaults(self):
        tc = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="test",
            expected_tools=["tool_a"],
        )
        assert tc.param_rules == []
        assert tc.context == {}
        assert tc.tags == []
        assert tc.description is None

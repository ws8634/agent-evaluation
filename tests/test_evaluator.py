import pytest

from agent_tool_eval.evaluator import ToolCallEvaluator
from agent_tool_eval.models import (
    EvalTestCase,
    MatchType,
    ParamRule,
    ToolCall,
    ToolCallResult,
)


class TestToolNameMatching:
    def test_exact_match_passes(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[ToolCall(name="get_weather", arguments={})]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="天气",
            expected_tools=["get_weather"],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.tool_name_matched is True
        assert result.passed is True

    def test_missing_tool_fails(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(tool_calls=[])
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="天气",
            expected_tools=["get_weather"],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.tool_name_matched is False
        assert result.passed is False
        assert "未调用任何工具" in str(result.failures)

    def test_extra_tool_fails(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="get_weather", arguments={}),
                    ToolCall(name="web_search", arguments={}),
                ]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="天气",
            expected_tools=["get_weather"],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.tool_name_matched is False
        assert "未预期的工具" in str(result.failures)


class TestParamMatching:
    def test_exact_param_match(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="get_weather", arguments={"city": "北京", "date": "明天"})
                ]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="天气",
            expected_tools=["get_weather"],
            param_rules=[
                ParamRule(key="city", expected="北京", match_type=MatchType.EXACT),
            ],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.param_matched is True
        assert result.passed is True

    def test_contains_param_match(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="web_search", arguments={"query": "最新人工智能新闻"})
                ]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="搜索",
            expected_tools=["web_search"],
            param_rules=[
                ParamRule(key="query", expected="人工智能", match_type=MatchType.CONTAINS),
            ],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.param_matched is True
        assert result.passed is True

    def test_regex_param_match(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="calculator", arguments={"operation": "multiply"})
                ]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="计算",
            expected_tools=["calculator"],
            param_rules=[
                ParamRule(key="operation", expected="^(multiply|divide)$", match_type=MatchType.REGEX),
            ],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.param_matched is True
        assert result.passed is True

    def test_param_mismatch_fails(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="get_weather", arguments={"city": "上海"})
                ]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="天气",
            expected_tools=["get_weather"],
            param_rules=[
                ParamRule(key="city", expected="北京", match_type=MatchType.EXACT),
            ],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.param_matched is False
        assert result.passed is False

    def test_missing_param_fails(self):
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="get_weather", arguments={})
                ]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="天气",
            expected_tools=["get_weather"],
            param_rules=[
                ParamRule(key="city", expected="北京", match_type=MatchType.EXACT),
            ],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.param_matched is False
        assert "未在任何工具调用中找到" in str(result.failures)


class TestCustomMatcher:
    def test_custom_matcher_passes(self):
        def is_positive(value, key):
            return isinstance(value, (int, float)) and value > 0
        
        def agent(prompt, **kwargs):
            return ToolCallResult(
                tool_calls=[
                    ToolCall(name="calculator", arguments={"a": 10, "b": 5})
                ]
            )
        
        evaluator = ToolCallEvaluator(
            agent_callable=agent,
            custom_matchers={"is_positive": is_positive},
        )
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="计算",
            expected_tools=["calculator"],
            param_rules=[
                ParamRule(key="a", expected="is_positive", match_type=MatchType.CUSTOM),
            ],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.param_matched is True


class TestEvaluateMultiple:
    def test_evaluate_multiple_cases(self):
        call_count = [0]
        
        def agent(prompt, **kwargs):
            call_count[0] += 1
            if "天气" in prompt:
                return ToolCallResult(
                    tool_calls=[ToolCall(name="get_weather", arguments={"city": "北京"})]
                )
            return ToolCallResult(
                tool_calls=[ToolCall(name="web_search", arguments={"query": prompt})]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_cases = [
            EvalTestCase(
                id="TC001",
                name="天气查询",
                input_prompt="北京天气",
                expected_tools=["get_weather"],
            ),
            EvalTestCase(
                id="TC002",
                name="网页搜索",
                input_prompt="搜索新闻",
                expected_tools=["web_search"],
            ),
        ]
        
        summary = evaluator.evaluate(test_cases)
        
        assert summary.total == 2
        assert summary.passed == 2
        assert summary.failed == 0
        assert summary.tool_name_matched == 2
        assert summary.param_matched == 2
        assert summary.pass_rate == 1.0
        assert call_count[0] == 2

    def test_mixed_results(self):
        def agent(prompt, **kwargs):
            if "天气" in prompt:
                return ToolCallResult(
                    tool_calls=[ToolCall(name="get_weather", arguments={"city": "北京"})]
                )
            return ToolCallResult(
                tool_calls=[]
            )
        
        evaluator = ToolCallEvaluator(agent)
        test_cases = [
            EvalTestCase(
                id="TC001",
                name="通过的用例",
                input_prompt="北京天气",
                expected_tools=["get_weather"],
            ),
            EvalTestCase(
                id="TC002",
                name="失败的用例",
                input_prompt="搜索新闻",
                expected_tools=["web_search"],
            ),
        ]
        
        summary = evaluator.evaluate(test_cases)
        
        assert summary.total == 2
        assert summary.passed == 1
        assert summary.failed == 1
        assert summary.tool_name_matched == 1
        assert summary.param_matched == 2
        assert summary.pass_rate == 0.5


class TestAgentErrorHandling:
    def test_agent_raises_error(self):
        def agent(prompt, **kwargs):
            raise ValueError("Agent error")
        
        evaluator = ToolCallEvaluator(agent)
        test_case = EvalTestCase(
            id="TC001",
            name="测试",
            input_prompt="test",
            expected_tools=["tool"],
        )
        
        result = evaluator.evaluate_test_case(test_case)
        assert result.passed is False
        assert result.tool_name_matched is False
        assert result.param_matched is False
        assert "智能体调用出错" in str(result.failures)

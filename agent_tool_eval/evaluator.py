import re
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple, Union

from .models import (
    EvalTestCase,
    EvaluationResult,
    EvaluationSummary,
    MatchType,
    ParamRule,
    ToolCall,
    ToolCallResult,
)


class AgentCallable(Protocol):
    def __call__(self, prompt: str, **kwargs) -> ToolCallResult: ...


class ToolCallEvaluator:
    def __init__(
        self,
        agent_callable: AgentCallable,
        custom_matchers: Optional[Dict[str, Callable[[Any, Any], bool]]] = None,
    ):
        self._agent_callable = agent_callable
        self._custom_matchers = custom_matchers or {}

    def _check_tool_name_match(
        self,
        actual_tool_calls: List[ToolCall],
        expected_tools: List[str],
    ) -> Tuple[bool, List[str]]:
        failures: List[str] = []
        
        actual_tool_names = {tc.name for tc in actual_tool_calls}
        expected_tool_names = set(expected_tools)
        
        missing_tools = expected_tool_names - actual_tool_names
        extra_tools = actual_tool_names - expected_tool_names
        
        if missing_tools:
            failures.append(f"缺少预期工具: {', '.join(sorted(missing_tools))}")
        
        if extra_tools:
            failures.append(f"调用了未预期的工具: {', '.join(sorted(extra_tools))}")
        
        if not actual_tool_calls:
            failures.append("未调用任何工具")
        
        matched = len(failures) == 0
        return matched, failures

    def _match_value(
        self,
        actual: Any,
        expected: Any,
        match_type: MatchType,
        rule_key: str,
    ) -> Tuple[bool, Optional[str]]:
        if match_type == MatchType.EXACT:
            if actual == expected:
                return True, None
            return False, f"参数 '{rule_key}' 值不匹配: 期望 {expected!r}, 实际 {actual!r}"
        
        elif match_type == MatchType.CONTAINS:
            if not isinstance(expected, str):
                return False, f"参数 '{rule_key}' 匹配类型 'contains' 要求期望值为字符串"
            if not isinstance(actual, str):
                return False, f"参数 '{rule_key}' 实际值不是字符串: {actual!r}"
            if expected in actual:
                return True, None
            return False, f"参数 '{rule_key}' 不包含期望的子串: 期望包含 '{expected}', 实际为 '{actual}'"
        
        elif match_type == MatchType.REGEX:
            if not isinstance(expected, str):
                return False, f"参数 '{rule_key}' 匹配类型 'regex' 要求期望值为字符串"
            try:
                pattern = re.compile(expected)
                if isinstance(actual, str) and pattern.search(actual):
                    return True, None
                return False, f"参数 '{rule_key}' 不匹配正则表达式: 模式 '{expected}', 实际值 {actual!r}"
            except re.error as e:
                return False, f"参数 '{rule_key}' 正则表达式无效: {e}"
        
        elif match_type == MatchType.CUSTOM:
            if expected not in self._custom_matchers:
                return False, f"参数 '{rule_key}' 找不到自定义匹配器: {expected}"
            matcher = self._custom_matchers[expected]
            try:
                if matcher(actual, rule_key):
                    return True, None
                return False, f"参数 '{rule_key}' 自定义匹配失败"
            except Exception as e:
                return False, f"参数 '{rule_key}' 自定义匹配器执行出错: {e}"
        
        return False, f"未知的匹配类型: {match_type}"

    def _check_param_match(
        self,
        actual_tool_calls: List[ToolCall],
        param_rules: List[ParamRule],
    ) -> Tuple[bool, List[str]]:
        if not param_rules:
            return True, []
        
        failures: List[str] = []
        
        for rule in param_rules:
            key = rule.key
            found = False
            
            for tool_call in actual_tool_calls:
                if key in tool_call.arguments:
                    found = True
                    actual_value = tool_call.arguments[key]
                    matched, error = self._match_value(
                        actual_value,
                        rule.expected,
                        rule.match_type,
                        key,
                    )
                    if not matched and error:
                        failures.append(error)
                    break
            
            if not found:
                failures.append(f"参数 '{key}' 未在任何工具调用中找到")
        
        matched = len(failures) == 0
        return matched, failures

    def evaluate_test_case(self, test_case: EvalTestCase) -> EvaluationResult:
        failures: List[str] = []
        
        try:
            result = self._agent_callable(
                prompt=test_case.input_prompt,
                context=test_case.context,
            )
        except Exception as e:
            failures.append(f"智能体调用出错: {e}")
            return EvaluationResult(
                test_case_id=test_case.id,
                test_case_name=test_case.name,
                passed=False,
                tool_name_matched=False,
                param_matched=False,
                actual_tool_calls=[],
                expected_tools=test_case.expected_tools,
                failures=failures,
                metadata={"error": str(e)},
            )
        
        tool_name_matched, tool_failures = self._check_tool_name_match(
            result.tool_calls,
            test_case.expected_tools,
        )
        failures.extend(tool_failures)
        
        param_matched, param_failures = self._check_param_match(
            result.tool_calls,
            test_case.param_rules,
        )
        failures.extend(param_failures)
        
        passed = tool_name_matched and param_matched
        
        return EvaluationResult(
            test_case_id=test_case.id,
            test_case_name=test_case.name,
            passed=passed,
            tool_name_matched=tool_name_matched,
            param_matched=param_matched,
            actual_tool_calls=result.tool_calls,
            expected_tools=test_case.expected_tools,
            failures=failures,
            metadata={"raw_output": result.raw_output} if result.raw_output else {},
        )

    def evaluate(
        self,
        test_cases: List[EvalTestCase],
    ) -> EvaluationSummary:
        results: List[EvaluationResult] = []
        
        for test_case in test_cases:
            result = self.evaluate_test_case(test_case)
            results.append(result)
        
        total = len(results)
        passed = sum(1 for r in results if r.passed)
        failed = total - passed
        tool_name_matched = sum(1 for r in results if r.tool_name_matched)
        param_matched = sum(1 for r in results if r.param_matched)
        
        def safe_rate(num: int, total: int) -> float:
            return num / total if total > 0 else 0.0
        
        pass_rate = safe_rate(passed, total)
        tool_name_match_rate = safe_rate(tool_name_matched, total)
        param_match_rate = safe_rate(param_matched, total)
        
        timestamp = datetime.now().isoformat()
        
        return EvaluationSummary(
            total=total,
            passed=passed,
            failed=failed,
            tool_name_matched=tool_name_matched,
            param_matched=param_matched,
            pass_rate=pass_rate,
            tool_name_match_rate=tool_name_match_rate,
            param_match_rate=param_match_rate,
            results=results,
            timestamp=timestamp,
        )

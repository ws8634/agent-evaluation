import re
from typing import Any, Callable, Dict, List, Optional, Pattern, Union

from .models import ToolCall, ToolCallResult


class MockToolResponse:
    def __init__(
        self,
        tool_name: str,
        arguments: Optional[Dict[str, Any]] = None,
        condition: Optional[Union[str, Pattern[str], Callable[[str], bool]]] = None,
    ):
        self.tool_name = tool_name
        self.arguments = arguments or {}
        self.condition = condition

    def matches(self, prompt: str) -> bool:
        if self.condition is None:
            return True
        
        if callable(self.condition):
            return self.condition(prompt)
        
        if isinstance(self.condition, Pattern):
            return bool(self.condition.search(prompt))
        
        if isinstance(self.condition, str):
            return self.condition.lower() in prompt.lower()
        
        return False


class MockAgent:
    def __init__(
        self,
        responses: Optional[List[MockToolResponse]] = None,
        default_tool_name: Optional[str] = None,
        default_arguments: Optional[Dict[str, Any]] = None,
        raw_output: Optional[str] = None,
    ):
        self._responses = responses or []
        self._default_tool_name = default_tool_name
        self._default_arguments = default_arguments or {}
        self._raw_output = raw_output
        self._call_count = 0

    def add_response(self, response: MockToolResponse) -> "MockAgent":
        self._responses.append(response)
        return self

    def set_default(
        self,
        tool_name: Optional[str],
        arguments: Optional[Dict[str, Any]] = None,
    ) -> "MockAgent":
        self._default_tool_name = tool_name
        if arguments is not None:
            self._default_arguments = arguments
        return self

    def set_raw_output(self, output: Optional[str]) -> "MockAgent":
        self._raw_output = output
        return self

    def __call__(self, prompt: str, **kwargs) -> ToolCallResult:
        tool_calls: List[ToolCall] = []
        
        for response in self._responses:
            if response.matches(prompt):
                tool_calls.append(ToolCall(
                    name=response.tool_name,
                    arguments=response.arguments.copy(),
                ))
        
        if not tool_calls and self._default_tool_name:
            tool_calls.append(ToolCall(
                name=self._default_tool_name,
                arguments=self._default_arguments.copy(),
            ))
        
        raw_output = self._raw_output
        if raw_output is None and tool_calls:
            raw_output = f"Mock call: {[tc.name for tc in tool_calls]}"
        
        self._call_count += 1
        
        return ToolCallResult(
            tool_calls=tool_calls,
            raw_output=raw_output,
        )

    @property
    def call_count(self) -> int:
        return self._call_count

    def reset(self) -> "MockAgent":
        self._call_count = 0
        return self


def create_mock_agent(
    tool_name: Optional[str] = None,
    arguments: Optional[Dict[str, Any]] = None,
    raw_output: Optional[str] = None,
) -> MockAgent:
    return MockAgent(
        default_tool_name=tool_name,
        default_arguments=arguments,
        raw_output=raw_output,
    )


def create_fixed_response_agent(
    tool_name: str,
    arguments: Optional[Dict[str, Any]] = None,
) -> MockAgent:
    response = MockToolResponse(
        tool_name=tool_name,
        arguments=arguments or {},
        condition=None,
    )
    return MockAgent(responses=[response])


def create_keyword_matching_agent(
    rules: Dict[str, Dict[str, Any]],
) -> MockAgent:
    responses: List[MockToolResponse] = []
    
    for keyword, config in rules.items():
        tool_name = config.get("tool_name", keyword)
        arguments = config.get("arguments", {})
        responses.append(MockToolResponse(
            tool_name=tool_name,
            arguments=arguments,
            condition=keyword,
        ))
    
    return MockAgent(responses=responses)

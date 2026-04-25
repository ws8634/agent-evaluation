import pytest

from agent_tool_eval.mock_agent import (
    MockAgent,
    MockToolResponse,
    create_fixed_response_agent,
    create_keyword_matching_agent,
    create_mock_agent,
)


class TestMockToolResponse:
    def test_matches_without_condition(self):
        response = MockToolResponse(tool_name="test_tool")
        assert response.matches("any prompt") is True

    def test_matches_with_string_condition(self):
        response = MockToolResponse(
            tool_name="get_weather",
            condition="天气",
        )
        assert response.matches("明天北京天气怎么样？") is True
        assert response.matches("搜索新闻") is False

    def test_matches_with_callable_condition(self):
        def has_weather(prompt: str) -> bool:
            return "weather" in prompt.lower()
        
        response = MockToolResponse(
            tool_name="get_weather",
            condition=has_weather,
        )
        assert response.matches("What's the weather today?") is True
        assert response.matches("Hello world") is False

    def test_matches_with_regex_condition(self):
        import re
        pattern = re.compile(r"\d+\s*[xX*]\s*\d+")
        
        response = MockToolResponse(
            tool_name="calculator",
            condition=pattern,
        )
        assert response.matches("计算 5 * 3 等于多少") is True
        assert response.matches("计算加法") is False


class TestMockAgent:
    def test_default_response(self):
        agent = MockAgent(
            default_tool_name="default_tool",
            default_arguments={"key": "value"},
        )
        result = agent("any prompt")
        
        assert len(result.tool_calls) == 1
        assert result.tool_calls[0].name == "default_tool"
        assert result.tool_calls[0].arguments == {"key": "value"}

    def test_no_response_when_no_match(self):
        agent = MockAgent()
        result = agent("any prompt")
        
        assert len(result.tool_calls) == 0

    def test_add_response(self):
        agent = MockAgent()
        agent.add_response(MockToolResponse(
            tool_name="get_weather",
            condition="天气",
        ))
        
        result = agent("明天天气怎么样？")
        assert len(result.tool_calls) == 1
        assert result.tool_calls[0].name == "get_weather"

    def test_multiple_responses(self):
        agent = MockAgent()
        agent.add_response(MockToolResponse(
            tool_name="get_weather",
            condition="天气",
            arguments={"city": "北京"},
        ))
        agent.add_response(MockToolResponse(
            tool_name="web_search",
            condition="搜索",
            arguments={"query": "news"},
        ))
        
        result1 = agent("北京天气")
        assert len(result1.tool_calls) == 1
        assert result1.tool_calls[0].name == "get_weather"
        
        result2 = agent("搜索新闻")
        assert len(result2.tool_calls) == 1
        assert result2.tool_calls[0].name == "web_search"

    def test_call_count_tracking(self):
        agent = MockAgent(default_tool_name="test_tool")
        
        assert agent.call_count == 0
        
        agent("prompt1")
        assert agent.call_count == 1
        
        agent("prompt2")
        agent("prompt3")
        assert agent.call_count == 3

    def test_reset(self):
        agent = MockAgent(default_tool_name="test_tool")
        agent("prompt1")
        agent("prompt2")
        
        assert agent.call_count == 2
        
        agent.reset()
        assert agent.call_count == 0

    def test_set_default(self):
        agent = MockAgent()
        agent.set_default("new_tool", {"key": "value"})
        
        result = agent("prompt")
        assert result.tool_calls[0].name == "new_tool"
        assert result.tool_calls[0].arguments == {"key": "value"}

    def test_set_raw_output(self):
        agent = MockAgent(default_tool_name="test_tool")
        agent.set_raw_output("Custom output message")
        
        result = agent("prompt")
        assert result.raw_output == "Custom output message"

    def test_raw_output_generated_when_tools_called(self):
        agent = MockAgent(default_tool_name="test_tool")
        
        result = agent("prompt")
        assert result.raw_output is not None
        assert "test_tool" in result.raw_output


class TestHelperFunctions:
    def test_create_mock_agent(self):
        agent = create_mock_agent(
            tool_name="weather",
            arguments={"city": "北京"},
        )
        
        result = agent("test")
        assert result.tool_calls[0].name == "weather"
        assert result.tool_calls[0].arguments == {"city": "北京"}

    def test_create_fixed_response_agent(self):
        agent = create_fixed_response_agent(
            tool_name="search",
            arguments={"query": "test"},
        )
        
        result = agent("any prompt")
        assert len(result.tool_calls) == 1
        assert result.tool_calls[0].name == "search"

    def test_create_keyword_matching_agent(self):
        agent = create_keyword_matching_agent({
            "天气": {"tool_name": "get_weather", "arguments": {"city": "北京"}},
            "搜索": {"tool_name": "web_search", "arguments": {"query": "新闻"}},
        })
        
        result1 = agent("明天天气怎么样？")
        assert result1.tool_calls[0].name == "get_weather"
        
        result2 = agent("搜索一下")
        assert result2.tool_calls[0].name == "web_search"

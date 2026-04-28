from agent_tool_eval import ToolCall, ToolCallResult


def my_agent(prompt: str, **kwargs) -> ToolCallResult:
    """示例自定义智能体，根据提示词内容决定调用哪个工具"""
    
    tool_calls = []
    
    prompt_lower = prompt.lower()
    
    if "天气" in prompt_lower or "weather" in prompt_lower:
        tool_calls.append(ToolCall(
            name="get_weather",
            arguments={
                "city": "北京",
                "date": "明天",
            }
        ))
    
    if "搜索" in prompt_lower or "search" in prompt_lower:
        tool_calls.append(ToolCall(
            name="web_search",
            arguments={
                "query": "人工智能新闻",
            }
        ))
    
    if "计算" in prompt_lower or "calculate" in prompt_lower:
        tool_calls.append(ToolCall(
            name="calculator",
            arguments={
                "a": 256,
                "b": 42,
                "operation": "multiply",
            }
        ))
    
    if "读取" in prompt_lower or "read" in prompt_lower:
        tool_calls.append(ToolCall(
            name="read_file",
            arguments={
                "file_path": "/home/user/documents/report.pdf",
            }
        ))
    
    return ToolCallResult(
        tool_calls=tool_calls,
        raw_output=f"Processed prompt: {prompt[:50]}...",
    )


def perfect_agent(prompt: str, **kwargs) -> ToolCallResult:
    """完美匹配所有示例用例的模拟智能体"""
    
    tool_calls = []
    
    if "天气" in prompt:
        tool_calls.append(ToolCall(
            name="get_weather",
            arguments={
                "city": "北京",
                "date": "明天上午",
            }
        ))
    
    if "人工智能新闻" in prompt:
        tool_calls.append(ToolCall(
            name="web_search",
            arguments={
                "query": "最新的人工智能新闻报道",
            }
        ))
    
    if "256 乘以 42" in prompt:
        tool_calls.append(ToolCall(
            name="calculator",
            arguments={
                "a": 256,
                "b": 42,
                "operation": "multiply",
            }
        ))
    
    if "report.pdf" in prompt:
        tool_calls.append(ToolCall(
            name="read_file",
            arguments={
                "file_path": "/home/user/documents/report.pdf",
            }
        ))
    
    return ToolCallResult(
        tool_calls=tool_calls,
        raw_output="Perfect agent response",
    )

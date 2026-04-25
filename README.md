# Agent Tool Evaluation Framework

智能体工具调用评测框架 - 无需 API 密钥，一键运行。

## 快速开始

### 1. 安装依赖

```bash
pip install -e ".[dev]"
```

### 2. 运行所有测试

```bash
pytest
```

### 3. 执行示例评测

```bash
# 使用模拟工具执行评测
agent-eval run examples/test_cases -m get_weather -k city=北京

# 使用自定义智能体
agent-eval run examples/test_cases -a examples.custom_agent:perfect_agent

# 保存报告到文件
agent-eval run examples/test_cases -a examples.custom_agent:my_agent -o report.json

# 查看所有用例详情
agent-eval run examples/test_cases -a examples.custom_agent:perfect_agent --show-all
```

### 4. 列出测试用例

```bash
agent-eval list examples/test_cases
```

## 项目结构

```
.
├── agent_tool_eval/          # 核心框架
│   ├── __init__.py
│   ├── models.py             # 数据模型
│   ├── evaluator.py          # 评测引擎
│   ├── loader.py             # 用例加载器
│   ├── mock_agent.py         # 模拟智能体
│   ├── report.py             # 报告生成
│   └── cli.py                # 命令行工具
├── examples/
│   ├── test_cases/           # 示例测试用例
│   │   ├── 01_weather_query.yaml
│   │   ├── 02_web_search.yaml
│   │   ├── 03_calculator.yaml
│   │   └── 04_file_operation.json
│   └── custom_agent.py       # 示例自定义智能体
├── tests/                    # pytest 测试
├── pyproject.toml            # 依赖配置
└── README.md
```

## 测试用例格式

### YAML 格式

```yaml
id: "TC001"
name: "天气查询工具调用"
input_prompt: "明天北京的天气怎么样？"
expected_tools:
  - "get_weather"
param_rules:
  - key: "city"
    expected: "北京"
    match_type: "exact"    # exact | contains | regex | custom
tags:
  - "weather"
```

### 支持的参数匹配类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `exact` | 精确匹配 | `expected: "北京"` |
| `contains` | 包含子串 | `expected: "北京"` |
| `regex` | 正则匹配 | `expected: "^test.*"` |
| `custom` | 自定义匹配器 | 代码中注册 |

## 自定义智能体

创建一个接受 `prompt` 参数并返回 `ToolCallResult` 的函数：

```python
from agent_tool_eval import ToolCall, ToolCallResult

def my_agent(prompt: str, **kwargs) -> ToolCallResult:
    tool_calls = []
    
    if "天气" in prompt:
        tool_calls.append(ToolCall(
            name="get_weather",
            arguments={"city": "北京", "date": "明天"}
        ))
    
    return ToolCallResult(
        tool_calls=tool_calls,
        raw_output="Agent response"
    )
```

运行：

```bash
agent-eval run examples/test_cases -a your_module:my_agent
```

## 验收标准验证

以下命令无需任何 API 密钥即可运行：

```bash
# 1. 安装依赖
pip install -e ".[dev]"

# 2. 运行所有测试（全部通过）
pytest

# 3. 执行示例评测
agent-eval run examples/test_cases -a examples.custom_agent:perfect_agent

# 4. 查看生成的报告（可选）
agent-eval run examples/test_cases -a examples.custom_agent:my_agent -o report.json
cat report.json
```

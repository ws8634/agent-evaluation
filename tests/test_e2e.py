import json
import tempfile
from pathlib import Path

import pytest

from agent_tool_eval import (
    EvalTestCase,
    EvaluationSummary,
    ReportGenerator,
    ToolCall,
    ToolCallEvaluator,
    ToolCallResult,
    create_mock_agent,
    load_test_cases,
)


class TestEndToEnd:
    def test_full_evaluation_flow(self):
        def test_agent(prompt: str, **kwargs) -> ToolCallResult:
            tool_calls = []
            
            if "天气" in prompt:
                tool_calls.append(ToolCall(
                    name="get_weather",
                    arguments={"city": "北京", "date": "明天"}
                ))
            
            if "搜索" in prompt:
                tool_calls.append(ToolCall(
                    name="web_search",
                    arguments={"query": "人工智能新闻"}
                ))
            
            return ToolCallResult(tool_calls=tool_calls)
        
        test_cases = [
            EvalTestCase(
                id="TC001",
                name="天气查询测试",
                input_prompt="明天北京的天气怎么样？",
                expected_tools=["get_weather"],
            ),
            EvalTestCase(
                id="TC002",
                name="网页搜索测试",
                input_prompt="搜索一下最新的人工智能新闻",
                expected_tools=["web_search"],
            ),
        ]
        
        evaluator = ToolCallEvaluator(agent_callable=test_agent)
        summary = evaluator.evaluate(test_cases)
        
        assert isinstance(summary, EvaluationSummary)
        assert summary.total == 2
        assert summary.passed == 2
        assert summary.failed == 0
        assert summary.tool_name_matched == 2
        assert summary.param_matched == 2
        assert summary.pass_rate == 1.0
        
        for result in summary.results:
            assert result.passed is True
            assert result.tool_name_matched is True
            assert result.param_matched is True
            assert len(result.failures) == 0

    def test_report_generation(self):
        agent = create_mock_agent(
            tool_name="test_tool",
            arguments={"key": "value"},
        )
        
        test_cases = [
            EvalTestCase(
                id="TC001",
                name="通过的用例",
                input_prompt="test",
                expected_tools=["test_tool"],
            ),
        ]
        
        evaluator = ToolCallEvaluator(agent)
        summary = evaluator.evaluate(test_cases)
        
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = Path(tmpdir) / "report.json"
            
            reporter = ReportGenerator()
            reporter.save_json_report(summary, str(output_path))
            
            assert output_path.exists()
            
            with open(output_path, "r", encoding="utf-8") as f:
                report_data = json.load(f)
            
            assert "summary" in report_data
            assert "results" in report_data
            assert report_data["summary"]["total"] == 1
            assert report_data["summary"]["passed"] == 1
            assert len(report_data["results"]) == 1
            assert report_data["results"][0]["test_case_id"] == "TC001"

    def test_load_examples_directory(self):
        project_root = Path(__file__).parent.parent
        examples_dir = project_root / "examples" / "test_cases"
        
        if not examples_dir.exists():
            pytest.skip("Examples directory not found")
        
        test_cases = load_test_cases(examples_dir)
        
        assert len(test_cases) >= 4
        
        for tc in test_cases:
            assert tc.id is not None
            assert tc.name is not None
            assert tc.input_prompt is not None
            assert len(tc.expected_tools) > 0

    def test_mixed_pass_fail_scenario(self):
        call_count = [0]
        
        def agent(prompt: str, **kwargs) -> ToolCallResult:
            call_count[0] += 1
            
            if call_count[0] == 1:
                return ToolCallResult(
                    tool_calls=[ToolCall(
                        name="get_weather",
                        arguments={"city": "北京"}
                    )]
                )
            else:
                return ToolCallResult(
                    tool_calls=[ToolCall(
                        name="wrong_tool",
                        arguments={}
                    )]
                )
        
        test_cases = [
            EvalTestCase(
                id="TC001",
                name="通过的用例",
                input_prompt="test1",
                expected_tools=["get_weather"],
            ),
            EvalTestCase(
                id="TC002",
                name="失败的用例",
                input_prompt="test2",
                expected_tools=["web_search"],
            ),
        ]
        
        evaluator = ToolCallEvaluator(agent)
        summary = evaluator.evaluate(test_cases)
        
        assert summary.total == 2
        assert summary.passed == 1
        assert summary.failed == 1
        assert summary.tool_name_matched == 1
        assert summary.pass_rate == 0.5
        
        passed_result = [r for r in summary.results if r.passed][0]
        failed_result = [r for r in summary.results if not r.passed][0]
        
        assert passed_result.test_case_id == "TC001"
        assert failed_result.test_case_id == "TC002"
        assert len(failed_result.failures) > 0

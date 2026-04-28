import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table

from .models import EvaluationResult, EvaluationSummary


class ReportGenerator:
    def __init__(self, console: Optional[Console] = None):
        self._console = console or Console()

    def _format_percent(self, value: float) -> str:
        return f"{value * 100:.1f}%"

    def _format_bool(self, value: bool) -> str:
        if value:
            return "[green]✓[/green]"
        return "[red]✗[/red]"

    def print_summary(self, summary: EvaluationSummary) -> None:
        self._console.print("\n[bold blue]════════════════════════════════════════[/bold blue]")
        self._console.print("[bold blue]           评测结果汇总[/bold blue]")
        self._console.print("[bold blue]════════════════════════════════════════[/bold blue]\n")

        stats_table = Table(show_header=True, header_style="bold magenta")
        stats_table.add_column("指标", style="dim", width=20)
        stats_table.add_column("数值", justify="right")

        stats_table.add_row("总用例数", str(summary.total))
        stats_table.add_row("通过数", f"[green]{summary.passed}[/green]")
        stats_table.add_row("失败数", f"[red]{summary.failed}[/red]")
        stats_table.add_row("工具名匹配", f"[cyan]{summary.tool_name_matched} ({self._format_percent(summary.tool_name_match_rate)})[/cyan]")
        stats_table.add_row("参数匹配", f"[cyan]{summary.param_matched} ({self._format_percent(summary.param_match_rate)})[/cyan]")
        stats_table.add_row("总通过率", f"[bold]{self._format_percent(summary.pass_rate)}[/bold]")

        self._console.print(stats_table)

    def print_results(self, summary: EvaluationSummary, show_all: bool = False) -> None:
        self._console.print("\n[bold magenta]────────────────────────────────────────[/bold magenta]")
        self._console.print("[bold magenta]           详细结果[/bold magenta]")
        self._console.print("[bold magenta]────────────────────────────────────────[/bold magenta]\n")

        for result in summary.results:
            if not show_all and result.passed:
                continue

            status = "[green]✓ 通过[/green]" if result.passed else "[red]✗ 失败[/red]"
            self._console.print(f"[bold]{result.test_case_name}[/bold] ({result.test_case_id}) - {status}")
            
            if result.tool_name_matched:
                self._console.print(f"  工具名: [green]✓[/green] 预期: {result.expected_tools}")
            else:
                self._console.print(f"  工具名: [red]✗[/red] 预期: {result.expected_tools}, 实际: {[tc.name for tc in result.actual_tool_calls]}")
            
            if result.param_matched:
                self._console.print(f"  参数: [green]✓[/green]")
            else:
                self._console.print(f"  参数: [red]✗[/red]")
            
            if result.failures:
                self._console.print("  [red]失败原因:[/red]")
                for failure in result.failures:
                    self._console.print(f"    • {failure}")
            
            if result.actual_tool_calls:
                self._console.print("  [cyan]实际调用:[/cyan]")
                for tc in result.actual_tool_calls:
                    self._console.print(f"    • {tc.name}: {tc.arguments}")
            
            self._console.print("")

    def print_full_report(self, summary: EvaluationSummary) -> None:
        self.print_summary(summary)
        self.print_results(summary, show_all=False)
        
        if summary.passed < summary.total:
            self._console.print(f"\n[yellow]提示: 使用 --show-all 可查看全部用例详情[/yellow]")

    def save_json_report(
        self,
        summary: EvaluationSummary,
        output_path: str,
        indent: int = 2,
    ) -> Path:
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        report_data = {
            "summary": {
                "total": summary.total,
                "passed": summary.passed,
                "failed": summary.failed,
                "tool_name_matched": summary.tool_name_matched,
                "param_matched": summary.param_matched,
                "pass_rate": summary.pass_rate,
                "tool_name_match_rate": summary.tool_name_match_rate,
                "param_match_rate": summary.param_match_rate,
                "timestamp": summary.timestamp,
            },
            "results": [],
        }

        for result in summary.results:
            result_dict = {
                "test_case_id": result.test_case_id,
                "test_case_name": result.test_case_name,
                "passed": result.passed,
                "tool_name_matched": result.tool_name_matched,
                "param_matched": result.param_matched,
                "failures": result.failures,
                "expected_tools": result.expected_tools,
                "actual_tool_calls": [
                    {"name": tc.name, "arguments": tc.arguments}
                    for tc in result.actual_tool_calls
                ],
            }
            report_data["results"].append(result_dict)

        with open(output, "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=indent)

        return output

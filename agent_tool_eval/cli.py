import importlib
import sys
from pathlib import Path
from typing import Annotated, List, Optional

import typer
from rich.console import Console

from .evaluator import ToolCallEvaluator
from .loader import load_test_cases
from .mock_agent import create_keyword_matching_agent, create_mock_agent
from .models import ToolCallResult
from .report import ReportGenerator

app = typer.Typer(
    name="agent-eval",
    help="智能体工具调用评测框架",
    add_completion=False,
)

console = Console()


def _import_agent(import_path: str):
    if ":" not in import_path:
        raise ValueError(f"无效的导入路径: {import_path}, 格式应为 'module:function'")
    
    module_name, attr_name = import_path.split(":", 1)
    
    try:
        module = importlib.import_module(module_name)
    except ImportError as e:
        raise ValueError(f"无法导入模块 {module_name}: {e}")
    
    try:
        agent = getattr(module, attr_name)
    except AttributeError:
        raise ValueError(f"模块 {module_name} 中没有 {attr_name} 属性")
    
    if not callable(agent):
        raise ValueError(f"{attr_name} 不是可调用对象")
    
    return agent


def _create_agent_from_options(
    mock_tool: Optional[str],
    mock_kwargs: Optional[List[str]],
    agent_path: Optional[str],
):
    if agent_path:
        return _import_agent(agent_path)
    
    if mock_tool:
        arguments = {}
        if mock_kwargs:
            for kwarg in mock_kwargs:
                if "=" in kwarg:
                    key, value = kwarg.split("=", 1)
                    if value.lower() == "true":
                        arguments[key] = True
                    elif value.lower() == "false":
                        arguments[key] = False
                    elif value.isdigit():
                        arguments[key] = int(value)
                    else:
                        try:
                            arguments[key] = float(value)
                        except ValueError:
                            arguments[key] = value
                else:
                    arguments[kwarg] = True
        
        return create_mock_agent(tool_name=mock_tool, arguments=arguments)
    
    return create_mock_agent(tool_name=None)


@app.command("run")
def run_evaluation(
    test_case_dir: Annotated[
        str,
        typer.Argument(help="测试用例目录或文件路径"),
    ],
    mock_tool: Annotated[
        Optional[str],
        typer.Option("--mock-tool", "-m", help="使用模拟工具，指定工具名称"),
    ] = None,
    mock_kwarg: Annotated[
        Optional[List[str]],
        typer.Option("--mock-kwarg", "-k", help="模拟工具参数，格式: key=value"),
    ] = None,
    agent: Annotated[
        Optional[str],
        typer.Option("--agent", "-a", help="自定义智能体入口，格式: module:function"),
    ] = None,
    output: Annotated[
        Optional[str],
        typer.Option("--output", "-o", help="JSON报告输出路径"),
    ] = None,
    show_all: Annotated[
        bool,
        typer.Option("--show-all/--no-show-all", help="显示所有用例详情，而非仅失败用例"),
    ] = False,
    recursive: Annotated[
        bool,
        typer.Option("--recursive/--no-recursive", help="递归搜索子目录中的测试用例"),
    ] = True,
):
    """执行智能体工具调用评测"""
    
    test_cases = load_test_cases(test_case_dir, recursive=recursive)
    
    if not test_cases:
        console.print(f"[red]错误: 未找到任何测试用例在 {test_case_dir}[/red]")
        raise typer.Exit(code=1)
    
    console.print(f"[green]已加载 {len(test_cases)} 个测试用例[/green]")
    
    try:
        agent_callable = _create_agent_from_options(mock_tool, mock_kwarg, agent)
    except ValueError as e:
        console.print(f"[red]错误: {e}[/red]")
        raise typer.Exit(code=1)
    
    evaluator = ToolCallEvaluator(agent_callable=agent_callable)
    
    with console.status("[bold blue]正在执行评测...[/bold blue]"):
        summary = evaluator.evaluate(test_cases)
    
    reporter = ReportGenerator(console=console)
    
    if show_all:
        reporter.print_summary(summary)
        reporter.print_results(summary, show_all=True)
    else:
        reporter.print_full_report(summary)
    
    if output:
        output_path = reporter.save_json_report(summary, output)
        console.print(f"\n[green]报告已保存至: {output_path}[/green]")
    
    if summary.failed > 0:
        raise typer.Exit(code=1)


@app.command("list")
def list_test_cases(
    test_case_dir: Annotated[
        str,
        typer.Argument(help="测试用例目录或文件路径"),
    ],
    recursive: Annotated[
        bool,
        typer.Option("--recursive/--no-recursive", help="递归搜索子目录"),
    ] = True,
):
    """列出所有测试用例"""
    
    test_cases = load_test_cases(test_case_dir, recursive=recursive)
    
    if not test_cases:
        console.print(f"[yellow]未找到任何测试用例在 {test_case_dir}[/yellow]")
        return
    
    console.print(f"[bold]共找到 {len(test_cases)} 个测试用例:[/bold]\n")
    
    for tc in test_cases:
        console.print(f"  [cyan]{tc.id}[/cyan] - [bold]{tc.name}[/bold]")
        if tc.description:
            console.print(f"      {tc.description}")
        console.print(f"      预期工具: {tc.expected_tools}")
        if tc.tags:
            console.print(f"      标签: {tc.tags}")
        console.print("")


def main():
    app()


if __name__ == "__main__":
    main()

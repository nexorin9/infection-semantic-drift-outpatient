"""
CLI彩色报告生成器：使用Rich库生成彩色终端输出。
"""

import logging
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box
from typing import Dict, List
from .alert_engine import Alert, AlertLevel

logger = logging.getLogger(__name__)


class CLIReport:
    """CLI彩色报告生成器"""

    def __init__(self, use_color: bool = True):
        self.console = Console(color_system="auto" if use_color else None)

    def print_banner(self, title: str):
        """打印横幅"""
        panel = Panel(
            f"[bold cyan]{title}[/bold cyan]",
            box=box.DOUBLE,
            style="cyan"
        )
        self.console.print(panel)

    def print_drift_status(
        self,
        department: str,
        drift_score: float,
        threshold: float,
        ewma_value: float,
        ucl: float,
        lcl: float
    ):
        """打印漂移状态"""
        status = "[green]正常[/green]" if drift_score <= threshold else "[red]异常[/red]"

        table = Table(box=box.SIMPLE)
        table.add_column("科室", style="cyan")
        table.add_column("漂移分数", style="yellow")
        table.add_column("阈值", style="dim")
        table.add_column("EWMA值", style="blue")
        table.add_column("控制限(UCL/LCL)", style="dim")
        table.add_column("状态", style="bold")

        table.add_row(
            department,
            f"{drift_score:.4f}",
            f"{threshold:.4f}",
            f"{ewma_value:.4f}",
            f"{ucl:.4f} / {lcl:.4f}",
            status
        )

        self.console.print(table)

    def print_ewma_chart(self, ewma_values: List[float], drift_history: List[float], ucl: float, lcl: float):
        """打印EWMA控制图（文本模式）"""
        if not ewma_values:
            return

        # 简单文本柱状图
        max_val = max(max(ewma_values), max(drift_history), ucl) * 1.1

        self.console.print("\n[bold]EWMA控制图:[/bold]")
        self.console.print(f"UCL={ucl:.4f}  LCL={lcl:.4f}")

        # 打印最近20个点
        n = min(20, len(drift_history))
        for i in range(n):
            idx = len(drift_history) - n + i
            val = drift_history[idx]

            # 简单可视化
            bar_len = int((val / max_val) * 30) if max_val > 0 else 0
            marker = "●" if val > ucl or val < lcl else "○"
            self.console.print(
                f"  [{idx:03d}] {marker} {val:6.4f} {'█' * bar_len}"
            )

    def print_alerts(self, alerts: List[Alert]):
        """打印告警列表"""
        if not alerts:
            self.console.print("[dim]暂无告警[/dim]")
            return

        table = Table(box=box.ROUNDED, title="告警列表")
        table.add_column("时间", style="dim")
        table.add_column("级别", style="bold")
        table.add_column("科室", style="cyan")
        table.add_column("漂移分数", style="yellow")
        table.add_column("说明", style="white")

        for alert in alerts:
            level_color = {
                AlertLevel.INFO: "blue",
                AlertLevel.WARNING: "yellow",
                AlertLevel.CRITICAL: "red bold"
            }.get(alert.level, "white")

            table.add_row(
                alert.timestamp.split(" ")[-1] if " " in alert.timestamp else alert.timestamp,
                f"[{level_color}]{alert.level.value}[/{level_color}]",
                alert.department,
                f"{alert.drift_score:.4f}",
                alert.message[:60] + "..." if len(alert.message) > 60 else alert.message
            )

        self.console.print(table)

    def print_department_summary(self, summary: Dict[str, Dict]):
        """打印科室汇总"""
        table = Table(box=box.SIMPLE, title="科室漂移汇总")
        table.add_column("科室", style="cyan")
        table.add_column("告警数", style="yellow")
        table.add_column("平均分数", style="blue")
        table.add_column("最大分数", style="red")
        table.add_column("状态", style="bold")

        for dept, data in summary.items():
            status_color = "green" if data.get("is_normal", True) else "red"
            status_text = "正常" if data.get("is_normal", True) else "异常"
            table.add_row(
                dept,
                str(data.get("alert_count", 0)),
                f"{data.get('avg_score', 0):.4f}",
                f"{data.get('max_score', 0):.4f}",
                f"[{status_color}]{status_text}[/{status_color}]"
            )

        self.console.print(table)

    def print_success(self, message: str):
        """打印成功消息"""
        self.console.print(f"[green]✓[/green] {message}")

    def print_error(self, message: str):
        """打印错误消息"""
        self.console.print(f"[red]✗[/red] {message}")

    def print_info(self, message: str):
        """打印信息消息"""
        self.console.print(f"[blue]ℹ[/blue] {message}")
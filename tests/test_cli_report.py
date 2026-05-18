"""
测试 CLI 彩色报告生成器
"""

import pytest
from src.cli_report import CLIReport
from src.alert_engine import Alert, AlertLevel
from datetime import datetime


class TestCLIReport:
    """CLI报告测试"""

    def setup_method(self):
        """每个测试方法前初始化"""
        self.report = CLIReport(use_color=False)

    def test_init(self):
        """测试初始化"""
        assert self.report is not None
        assert self.report.console is not None

    def test_print_banner(self):
        """测试横幅打印（不抛异常）"""
        self.report.print_banner("测试标题")

    def test_print_drift_status(self):
        """测试漂移状态打印"""
        # 不抛异常即通过
        self.report.print_drift_status(
            department="呼吸科",
            drift_score=0.15,
            threshold=0.10,
            ewma_value=0.12,
            ucl=0.20,
            lcl=0.05
        )

    def test_print_ewma_chart(self):
        """测试EWMA控制图打印"""
        ewma_values = [0.10, 0.11, 0.12, 0.13, 0.14]
        drift_history = [0.08, 0.09, 0.10, 0.15, 0.18]
        # 不抛异常即通过
        self.report.print_ewma_chart(ewma_values, drift_history, ucl=0.20, lcl=0.05)

    def test_print_ewma_chart_empty(self):
        """测试EWMA控制图空数据"""
        self.report.print_ewma_chart([], [], ucl=0.20, lcl=0.05)

    def test_print_alerts_empty(self):
        """测试空告警列表打印"""
        self.report.print_alerts([])

    def test_print_alerts(self):
        """测试告警列表打印"""
        alerts = [
            Alert(
                level=AlertLevel.INFO,
                department="呼吸科",
                message="检测到轻微语义漂移",
                drift_score=0.06,
                drift_words=[("发热", 0.3), ("咳嗽", 0.2)],
                timestamp="2026-05-19 10:30:00"
            ),
            Alert(
                level=AlertLevel.WARNING,
                department="儿科",
                message="检测到显著语义漂移",
                drift_score=0.12,
                drift_words=[("腹泻", 0.4), ("呕吐", 0.3)],
                timestamp="2026-05-19 10:35:00"
            ),
            Alert(
                level=AlertLevel.CRITICAL,
                department="急诊科",
                message="检测到严重语义漂移",
                drift_score=0.25,
                drift_words=[("高热", 0.5), ("呼吸困难", 0.4)],
                timestamp="2026-05-19 10:40:00"
            ),
        ]
        # 不抛异常即通过
        self.report.print_alerts(alerts)

    def test_print_department_summary(self):
        """测试科室汇总打印"""
        summary = {
            "呼吸科": {"alert_count": 3, "avg_score": 0.12, "max_score": 0.18, "is_normal": False},
            "儿科": {"alert_count": 2, "avg_score": 0.08, "max_score": 0.10, "is_normal": True},
            "急诊科": {"alert_count": 5, "avg_score": 0.22, "max_score": 0.30, "is_normal": False},
        }
        # 不抛异常即通过
        self.report.print_department_summary(summary)

    def test_print_success(self):
        """测试成功消息打印"""
        self.report.print_success("操作成功")

    def test_print_error(self):
        """测试错误消息打印"""
        self.report.print_error("操作失败")

    def test_print_info(self):
        """测试信息消息打印"""
        self.report.print_info("信息消息")

    def test_alert_to_dict(self):
        """测试Alert对象序列化"""
        alert = Alert(
            level=AlertLevel.WARNING,
            department="呼吸科",
            message="测试消息",
            drift_score=0.15,
            drift_words=[("发热", 0.5)],
            timestamp="2026-05-19 10:00:00"
        )
        d = alert.to_dict()
        assert d["level"] == "WARNING"
        assert d["department"] == "呼吸科"
        assert d["drift_score"] == 0.15
        assert "发热" in str(d["drift_words"])

    def test_cli_report_no_color(self):
        """测试无彩色模式"""
        report = CLIReport(use_color=False)
        assert report.console.color_system is None

    def test_cli_report_with_color(self):
        """测试有彩色模式"""
        report = CLIReport(use_color=True)
        # Windows 终端可能不返回 "auto"，但对象应正常创建
        assert report.console is not None
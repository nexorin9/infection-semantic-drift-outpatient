#!/usr/bin/env python3
"""
门诊主诉语义漂移院感先行预警系统 - Python主程序入口
整合数据适配、NLP、JS-divergence、EWMA、告警、CLI报告流程
"""

import argparse
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from src.data_adapter import DataAdapter
from src.nlp_engine import NLPEngine
from src.js_divergence import JSDriftDetector
from src.ewma_engine import MultiDeptEWMA
from src.alert_engine import AlertEngine, AlertLevel
from src.cli_report import CLIReport


def parse_args():
    parser = argparse.ArgumentParser(
        description="门诊主诉语义漂移院感先行预警系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python main.py --data data/outpatient_chief_complaints.csv
  python main.py --data data/outpatient_chief_complaints.csv --date 2026-05-01
  python main.py --data data/outpatient_chief_complaints.csv --department 呼吸科
  python main.py --data data/outpatient_chief_complaints.csv --output results.json
  python main.py --config config.yaml
        """
    )
    parser.add_argument(
        "--data",
        type=str,
        default="data/outpatient_chief_complaints.csv",
        help="门诊主诉数据CSV文件路径"
    )
    parser.add_argument(
        "--config",
        type=str,
        default="config.yaml",
        help="配置文件路径"
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="分析日期 (YYYY-MM-DD格式)，默认为数据最后一天"
    )
    parser.add_argument(
        "--department",
        type=str,
        default=None,
        help="指定科室分析，默认为所有科室"
    )
    parser.add_argument(
        "--level",
        type=str,
        choices=["INFO", "WARNING", "CRITICAL"],
        default=None,
        help="最低告警级别"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="输出JSON结果文件路径"
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="禁用彩色输出"
    )
    parser.add_argument(
        "--window-size",
        type=int,
        default=7,
        help="滑动窗口大小（天）"
    )
    parser.add_argument(
        "--baseline-days",
        type=int,
        default=21,
        help="基线数据天数"
    )
    return parser.parse_args()


def load_config(config_path: str) -> dict:
    """加载配置文件"""
    config_file = Path(config_path)
    if not config_file.exists():
        # 返回默认配置
        return {
            "js_threshold": 0.1,
            "ewma_lambda": 0.3,
            "ewma_sigma": 2.5,
            "info_threshold": 0.05,
            "warning_threshold": 0.10,
            "critical_threshold": 0.20,
            "window_size": 7,
            "baseline_days": 21
        }

    import yaml
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def analyze_department(
    adapter: DataAdapter,
    nlp: NLPEngine,
    js_detector: JSDriftDetector,
    ewma_monitor: MultiDeptEWMA,
    alert_engine: AlertEngine,
    department: str,
    baseline_start: str,
    baseline_end: str,
    current_date: str,
    window_size: int = 7
) -> Tuple[Optional[float], bool, List, Dict]:
    """
    分析单个科室的漂移情况

    Returns:
        (drift_score, is_anomaly, alerts, ewma_status)
    """
    # 获取基线数据（正常时期）
    baseline_complaints = adapter.get_complaints_by_dept_date(
        department, baseline_start, baseline_end
    )

    # 获取当前窗口数据
    current_start = (datetime.strptime(current_date, "%Y-%m-%d") -
                     timedelta(days=window_size - 1)).strftime("%Y-%m-%d")
    current_complaints = adapter.get_complaints_by_dept_date(
        department, current_start, current_date
    )

    if not baseline_complaints or not current_complaints:
        return None, False, [], {}

    # 计算词频分布
    baseline_dist = nlp.compute_distribution_from_window(baseline_complaints)
    current_dist = nlp.compute_distribution_from_window(current_complaints)

    # 设置基线并检测漂移
    js_detector.set_baseline(baseline_dist)
    drift_score, is_drift, drift_words = js_detector.detect(current_dist)

    # EWMA检测
    if not hasattr(ewma_monitor, '_charts') or department not in ewma_monitor._charts:
        ewma_monitor.add_department(department)
        # 用历史数据建立基线
        historical_scores = []
        for d in range(14):
            day = (datetime.strptime(current_date, "%Y-%m-%d") -
                   timedelta(days=d + 1)).strftime("%Y-%m-%d")
            day_complaints = adapter.get_complaints_by_dept_date(
                department, day, day
            )
            if day_complaints:
                day_dist = nlp.compute_distribution_from_window(day_complaints)
                js_detector_temp = JSDriftDetector(threshold=0.5)
                js_detector_temp.set_baseline(baseline_dist)
                score, _, _ = js_detector_temp.detect(day_dist)
                historical_scores.append(score)

        if historical_scores:
            ewma_monitor.fit_department(department, historical_scores)

    ewma_value, is_anomaly, ucl, lcl = ewma_monitor.detect_department(department, drift_score)

    # 生成告警
    alerts = []
    if is_drift or is_anomaly:
        alert = alert_engine.create_alert(department, drift_score, drift_words)
        if alert:
            alerts.append(alert)

    ewma_status = {
        "ewma_value": ewma_value,
        "ucl": ucl,
        "lcl": lcl,
        "is_anomaly": is_anomaly
    }

    return drift_score, is_drift or is_anomaly, alerts, ewma_status


def main():
    args = parse_args()

    # 加载配置
    config = load_config(args.config)

    # 初始化组件
    data_path = args.data
    if not Path(data_path).is_absolute():
        data_path = Path(".") / data_path

    adapter = DataAdapter(str(data_path))
    try:
        adapter.load_data()
    except FileNotFoundError:
        print(f"错误: 数据文件不存在: {data_path}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"错误: 数据格式错误: {e}", file=sys.stderr)
        sys.exit(1)

    # 确定分析日期
    all_dates = sorted(adapter._df['date'].unique())
    # 转换为日期字符串
    all_dates = [d.strftime("%Y-%m-%d") if hasattr(d, 'strftime') else str(d)[:10] for d in all_dates]
    if args.date:
        current_date = args.date[:10] if len(args.date) > 10 else args.date
    else:
        current_date = all_dates[-1]

    # 计算日期范围
    window_size = args.window_size or config.get("window_size", 7)
    baseline_days = args.baseline_days or config.get("baseline_days", 21)

    baseline_end = (datetime.strptime(current_date, "%Y-%m-%d") -
                    timedelta(days=window_size)).strftime("%Y-%m-%d")
    baseline_start = (datetime.strptime(baseline_end, "%Y-%m-%d") -
                      timedelta(days=baseline_days)).strftime("%Y-%m-%d")

    # 确定要分析的科室
    departments = [args.department] if args.department else adapter.get_departments()

    # 初始化NLP引擎并用所有数据预训练以获取统一词表
    nlp = NLPEngine()
    all_complaints = []
    for dept in departments:
        dept_complaints = adapter.get_complaints_by_dept_date(dept, baseline_start, current_date)
        all_complaints.extend(dept_complaints)
    if all_complaints:
        nlp.fit(all_complaints)

    # 初始化JS漂移检测器（阈值会被每个科室单独配置）
    js_threshold = config.get("js_threshold", 0.1)

    # 初始化EWMA监控
    ewma_lambda = config.get("ewma_lambda", 0.3)
    ewma_sigma = config.get("ewma_sigma", 2.5)
    ewma_monitor = MultiDeptEWMA(lambda_=ewma_lambda, sigma=ewma_sigma)

    # 初始化告警引擎
    alert_engine = AlertEngine(
        info_threshold=config.get("info_threshold", 0.05),
        warning_threshold=config.get("warning_threshold", 0.10),
        critical_threshold=config.get("critical_threshold", 0.20)
    )

    # 初始化CLI报告
    cli_report = CLIReport(use_color=not args.no_color)

    cli_report.print_banner("门诊主诉语义漂移院感先行预警系统")
    cli_report.print_info(f"分析日期: {current_date}")
    cli_report.print_info(f"基线期间: {baseline_start} ~ {baseline_end}")
    cli_report.print_info(f"窗口大小: {window_size} 天")
    cli_report.print_info(f"分析科室数: {len(departments)}")

    # 收集所有告警
    all_alerts = []
    results = {}

    for dept in departments:
        # 每个科室使用独立的JS检测器（不同科室词频分布不同）
        js_detector = JSDriftDetector(threshold=js_threshold)
        drift_score, is_anomaly, alerts, ewma_status = analyze_department(
            adapter, nlp, js_detector, ewma_monitor, alert_engine,
            dept, baseline_start, baseline_end, current_date, window_size
        )

        if drift_score is not None:
            results[dept] = {
                "drift_score": float(drift_score),
                "is_anomaly": bool(is_anomaly),
                "ewma_value": float(ewma_status.get("ewma_value", 0)),
                "ucl": float(ewma_status.get("ucl", 0)),
                "lcl": float(ewma_status.get("lcl", 0)),
                "alert_count": len(alerts)
            }
            all_alerts.extend(alerts)

            cli_report.print_drift_status(
                dept,
                drift_score,
                js_threshold,
                ewma_status.get("ewma_value", 0),
                ewma_status.get("ucl", 0),
                ewma_status.get("lcl", 0)
            )

    # 过滤告警级别
    if args.level:
        level_map = {"INFO": AlertLevel.INFO, "WARNING": AlertLevel.WARNING, "CRITICAL": AlertLevel.CRITICAL}
        min_level = level_map[args.level]
        filtered_alerts = [a for a in all_alerts if a.level.value >= min_level.value]
    else:
        filtered_alerts = all_alerts

    # 打印告警
    if filtered_alerts:
        cli_report.print_alerts(filtered_alerts)
    else:
        cli_report.print_success("未检测到告警")

    # 打印科室汇总
    cli_report.print_department_summary(results)

    # 输出JSON结果
    output_data = {
        "analysis_date": current_date,
        "baseline_period": {"start": baseline_start, "end": baseline_end},
        "window_size": window_size,
        "config": config,
        "results": results,
        "alerts": [a.to_dict() for a in all_alerts]
    }

    if args.output:
        output_path = Path(args.output)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        cli_report.print_success(f"结果已保存到: {args.output}")

    # 返回状态码
    if any(r.get("is_anomaly", False) for r in results.values()):
        sys.exit(0)  # 有异常但仍正常退出
    sys.exit(0)


if __name__ == "__main__":
    main()
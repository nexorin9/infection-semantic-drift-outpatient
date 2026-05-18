"""
集成测试：端到端流程验证
测试完整流程（数据读取→NLP→JS→EWMA→告警→报告）
"""

import pytest
import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

import numpy as np

from src.data_adapter import DataAdapter
from src.nlp_engine import NLPEngine
from src.js_divergence import JSDriftDetector, js_divergence_sqrt
from src.ewma_engine import MultiDeptEWMA, EWMAControlChart
from src.alert_engine import AlertEngine, AlertLevel
from datetime import datetime, timedelta


class TestIntegration:
    """集成测试类"""

    @pytest.fixture
    def data_path(self):
        """数据文件路径"""
        return "data/outpatient_chief_complaints.csv"

    @pytest.fixture
    def config_values(self):
        """测试配置值"""
        return {
            "current_date": "2026-05-07",
            "baseline_start": "2026-04-09",
            "baseline_end": "2026-04-30",
            "window_size": 7,
            "js_threshold": 0.1,
            "ewma_lambda": 0.3,
            "ewma_sigma": 2.5,
            "info_threshold": 0.05,
            "warning_threshold": 0.10,
            "critical_threshold": 0.20
        }

    def test_data_adapter_integration(self, data_path):
        """测试数据适配器集成"""
        adapter = DataAdapter(data_path)
        df = adapter.load_data()

        # 验证数据加载
        assert len(df) > 0, "数据文件为空"
        assert 'date' in df.columns, "缺少date列"
        assert 'department' in df.columns, "缺少department列"
        assert 'chief_complaint' in df.columns, "缺少chief_complaint列"

        # 验证科室数据
        departments = adapter.get_departments()
        assert len(departments) > 0, "没有科室数据"
        assert '呼吸科' in departments, "呼吸科数据缺失"

    def test_nlp_engine_integration(self):
        """测试NLP引擎集成"""
        nlp = NLPEngine()

        # 测试分词
        texts = ['发热咳嗽', '腹痛腹泻', '头痛头晕']
        dist = nlp.get_word_frequency_distribution(texts)
        assert len(dist) > 0, "词频分布为空"
        assert '发热' in dist or '发热咳嗽' in str(dist), "分词功能异常"

        # 测试TF-IDF
        all_texts = ['咳嗽发热', '腹泻腹痛', '胸闷气短']
        nlp.fit(all_texts)
        vectors = nlp.transform(all_texts)
        assert vectors.shape[0] == len(all_texts), "TF-IDF转换失败"

    def test_js_divergence_integration(self):
        """测试JS-divergence集成"""
        # 相同分布
        p = [0.25, 0.25, 0.25, 0.25]
        q = [0.25, 0.25, 0.25, 0.25]
        score = js_divergence_sqrt(p, q)
        assert 0.0 <= score < 0.01, f"相同分布JS-divergence应该接近0，实际: {score}"

        # 不同分布
        p = [0.5, 0.3, 0.1, 0.1]
        q = [0.1, 0.1, 0.4, 0.4]
        score = js_divergence_sqrt(p, q)
        assert 0.1 < score < 0.5, f"不同分布JS-divergence应该在0.1-0.5之间，实际: {score}"

        # JS检测器
        detector = JSDriftDetector(threshold=0.15)
        baseline = np.array([0.25, 0.25, 0.25, 0.25])
        detector.set_baseline(baseline)

        current = np.array([0.1, 0.1, 0.4, 0.4])
        drift_score, is_drift, drift_words = detector.detect(current)
        assert drift_score > 0, "漂移分数应该大于0"
        assert is_drift == (drift_score > 0.15), "漂移判断逻辑错误"

    def test_ewma_engine_integration(self, config_values):
        """测试EWMA引擎集成"""
        # 测试单科室EWMA
        chart = EWMAControlChart(
            lambda_=config_values["ewma_lambda"],
            sigma=config_values["ewma_sigma"]
        )

        # 建立基线
        historical_scores = [0.05, 0.08, 0.06, 0.07, 0.09, 0.05, 0.06]
        chart.fit(historical_scores)

        # 检测异常
        new_scores = [0.08, 0.10, 0.15]
        for score in new_scores:
            ewma_val, is_anomaly, ucl, lcl = chart.detect(score)
            assert ewma_val >= 0, "EWMA值不能为负"

        # 测试多科室EWMA
        multi_ewma = MultiDeptEWMA(lambda_=0.3, sigma=2.5)
        multi_ewma.add_department("呼吸科")
        multi_ewma.add_department("儿科")

        for dept in ["呼吸科", "儿科"]:
            multi_ewma.fit_department(dept, historical_scores)

        # 检测
        for dept in ["呼吸科", "儿科"]:
            ewma_val, is_anomaly, ucl, lcl = multi_ewma.detect_department(dept, 0.12)
            assert ewma_val >= 0, f"{dept} EWMA值异常"

    def test_alert_engine_integration(self, config_values):
        """测试告警引擎集成"""
        alert_engine = AlertEngine(
            info_threshold=config_values["info_threshold"],
            warning_threshold=config_values["warning_threshold"],
            critical_threshold=config_values["critical_threshold"]
        )

        # 测试各级别告警
        drift_score_info = 0.06  # INFO级别
        drift_score_warning = 0.12  # WARNING级别
        drift_score_critical = 0.25  # CRITICAL级别

        # INFO告警
        alert1 = alert_engine.create_alert(
            "呼吸科", drift_score_info, [("发热", 0.1), ("咳嗽", 0.05)]
        )
        assert alert1 is not None, "INFO级别告警应该被创建"
        assert alert1.level == AlertLevel.INFO

        # WARNING告警
        alert2 = alert_engine.create_alert(
            "儿科", drift_score_warning, [("腹泻", 0.15), ("呕吐", 0.10)]
        )
        assert alert2 is not None, "WARNING级别告警应该被创建"
        assert alert2.level == AlertLevel.WARNING

        # CRITICAL告警
        alert3 = alert_engine.create_alert(
            "急诊科", drift_score_critical, [("高热", 0.20), ("昏迷", 0.15)]
        )
        assert alert3 is not None, "CRITICAL级别告警应该被创建"
        assert alert3.level == AlertLevel.CRITICAL

        # 测试告警历史
        history = alert_engine.get_history()
        assert len(history) >= 3, "告警历史应该包含至少3条记录"

        # 测试告警聚合
        alerts = [alert1, alert2, alert3]
        aggregated = alert_engine.aggregate_alerts(alerts)
        assert len(aggregated) > 0, "告警聚合结果不应为空"

    def test_end_to_end_workflow(self, data_path, config_values):
        """测试端到端工作流"""
        # 1. 加载数据
        adapter = DataAdapter(data_path)
        adapter.load_data()

        # 2. 初始化NLP引擎
        nlp = NLPEngine()

        # 3. 初始化组件
        js_detector = JSDriftDetector(threshold=config_values["js_threshold"])
        ewma_monitor = MultiDeptEWMA(
            lambda_=config_values["ewma_lambda"],
            sigma=config_values["ewma_sigma"]
        )
        alert_engine = AlertEngine(
            info_threshold=config_values["info_threshold"],
            warning_threshold=config_values["warning_threshold"],
            critical_threshold=config_values["critical_threshold"]
        )

        # 4. 选择测试科室
        test_dept = "呼吸科"
        baseline_start = config_values["baseline_start"]
        baseline_end = config_values["baseline_end"]
        current_date = config_values["current_date"]
        window_size = config_values["window_size"]

        # 5. 获取基线数据
        baseline_complaints = adapter.get_complaints_by_dept_date(
            test_dept, baseline_start, baseline_end
        )
        assert len(baseline_complaints) > 0, "基线数据为空"

        # 6. 获取当前窗口数据
        current_start = (datetime.strptime(current_date, "%Y-%m-%d") -
                        timedelta(days=window_size - 1)).strftime("%Y-%m-%d")
        current_complaints = adapter.get_complaints_by_dept_date(
            test_dept, current_start, current_date
        )
        assert len(current_complaints) > 0, "当前窗口数据为空"

        # 7. 计算词频分布
        baseline_dist = nlp.get_word_frequency_distribution(baseline_complaints)
        current_dist = nlp.get_word_frequency_distribution(current_complaints)

        # 转换为numpy数组（用于JS计算）
        all_words = list(set(baseline_dist.keys()) | set(current_dist.keys()))
        baseline_vec = [baseline_dist.get(w, 0.0) for w in all_words]
        current_vec = [current_dist.get(w, 0.0) for w in all_words]

        # 归一化
        total_baseline = sum(baseline_vec)
        total_current = sum(current_vec)
        if total_baseline > 0:
            baseline_vec = [v / total_baseline for v in baseline_vec]
        if total_current > 0:
            current_vec = [v / total_current for v in current_vec]

        # 8. 检测漂移
        js_detector.set_baseline(np.array(baseline_vec))
        drift_score, is_drift, drift_words = js_detector.detect(np.array(current_vec))

        # 9. EWMA检测（需要先建立基线）
        historical_scores = [0.05, 0.08, 0.06, 0.07, 0.09, 0.05, 0.06]
        ewma_monitor.add_department(test_dept)
        ewma_monitor.fit_department(test_dept, historical_scores)
        ewma_value, is_anomaly, ucl, lcl = ewma_monitor.detect_department(test_dept, drift_score)

        # 10. 生成告警
        if is_drift or is_anomaly:
            alert = alert_engine.create_alert(test_dept, drift_score, drift_words)
            assert alert is not None, "告警应该被创建"

        # 11. 验证结果
        assert drift_score >= 0, "漂移分数应该非负"
        assert ewma_value >= 0, "EWMA值应该非负"
        assert ucl > lcl, "UCL应该大于LCL"

        print(f"\n端到端测试完成:")
        print(f"  科室: {test_dept}")
        print(f"  漂移分数: {drift_score:.4f}")
        print(f"  是否漂移: {is_drift}")
        print(f"  EWMA值: {ewma_value:.4f}")
        print(f"  控制限: UCL={ucl:.4f}, LCL={lcl:.4f}")
        print(f"  异常: {is_anomaly}")
        print(f"  告警数: {len(alert_engine.get_history())}")

    def test_output_format(self, data_path, config_values):
        """测试输出格式"""
        from src.cli_report import CLIReport

        cli = CLIReport(use_color=False)

        # 测试漂移状态输出格式
        drift_score = 0.1234
        threshold = 0.1
        ewma_value = 0.15
        ucl = 0.2
        lcl = 0.05

        # 验证输出不抛异常
        try:
            cli.print_banner("测试Banner")
            cli.print_info("测试信息")
            cli.print_drift_status("呼吸科", drift_score, threshold, ewma_value, ucl, lcl)
            cli.print_success("测试成功")
            cli.print_error("测试错误")
        except Exception as e:
            pytest.fail(f"CLI输出抛异常: {e}")

    def test_multi_department_integration(self, data_path, config_values):
        """测试多科室并行监测"""
        adapter = DataAdapter(data_path)
        adapter.load_data()

        departments = ['呼吸科', '儿科', '急诊科']
        nlp = NLPEngine()
        ewma_monitor = MultiDeptEWMA(lambda_=0.3, sigma=2.5)
        alert_engine = AlertEngine()

        baseline_start = config_values["baseline_start"]
        baseline_end = config_values["baseline_end"]
        current_date = config_values["current_date"]

        results = {}
        for dept in departments:
            baseline = adapter.get_complaints_by_dept_date(dept, baseline_start, baseline_end)
            current = adapter.get_complaints_by_dept_date(
                dept,
                (datetime.strptime(current_date, "%Y-%m-%d") - timedelta(days=6)).strftime("%Y-%m-%d"),
                current_date
            )

            if not baseline or not current:
                continue

            # 计算分布
            baseline_dist = nlp.get_word_frequency_distribution(baseline)
            current_dist = nlp.get_word_frequency_distribution(current)

            # 转换为向量
            all_words = list(set(baseline_dist.keys()) | set(current_dist.keys()))
            baseline_vec = [baseline_dist.get(w, 0.0) for w in all_words]
            current_vec = [current_dist.get(w, 0.0) for w in all_words]

            # 归一化
            total_b = sum(baseline_vec) or 1
            total_c = sum(current_vec) or 1
            baseline_vec = [v / total_b for v in baseline_vec]
            current_vec = [v / total_c for v in current_vec]

            # 检测
            detector = JSDriftDetector(threshold=0.1)
            detector.set_baseline(np.array(baseline_vec))
            drift_score, _, _ = detector.detect(np.array(current_vec))

            # EWMA
            historical = [0.05, 0.08, 0.06, 0.07, 0.09, 0.05, 0.06]
            ewma_monitor.add_department(dept)
            ewma_monitor.fit_department(dept, historical)
            ewma_val, is_anomaly, ucl, lcl = ewma_monitor.detect_department(dept, drift_score)

            results[dept] = {
                "drift_score": drift_score,
                "ewma_value": ewma_val,
                "is_anomaly": is_anomaly
            }

        assert len(results) > 0, "多科室监测结果为空"
        assert '呼吸科' in results, "呼吸科结果缺失"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
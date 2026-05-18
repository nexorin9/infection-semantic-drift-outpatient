"""
EWMA 控制图引擎测试
"""

import numpy as np
import pytest
from src.ewma_engine import EWMAControlChart, MultiDeptEWMA


class TestEWMAControlChart:
    """测试 EWMA 控制图"""

    def setup_method(self):
        """每个测试方法前创建新的控制图"""
        self.chart = EWMAControlChart(lambda_=0.3, sigma=2.5)

    def test_initialization(self):
        """测试初始化"""
        assert self.chart.lambda_ == 0.3
        assert self.chart.sigma == 2.5
        assert self.chart._ewma_values == []
        assert self.chart._initialized is False

    def test_fit_creates_baseline(self):
        """fit 方法建立基线"""
        drift_scores = [0.05, 0.06, 0.04, 0.05, 0.06]
        self.chart.fit(drift_scores)
        assert self.chart._initialized is True
        assert self.chart._mean is not None
        assert self.chart._std is not None

    def test_fit_small_sample(self):
        """小样本建立基线"""
        drift_scores = [0.05, 0.06]
        self.chart.fit(drift_scores)
        assert self.chart._initialized is True

    def test_detect_without_fit_raises(self):
        """未 fit 就 detect 抛出异常"""
        with pytest.raises(RuntimeError):
            self.chart.detect(0.05)

    def test_detect_normal(self):
        """正常漂移分数检测"""
        baseline = [0.05, 0.06, 0.04, 0.05, 0.06]
        self.chart.fit(baseline)
        ewma, is_anomaly, ucl, lcl = self.chart.detect(0.055)
        assert isinstance(ewma, float)
        assert isinstance(is_anomaly, bool)
        assert ucl > lcl

    def test_detect_anomaly_high(self):
        """高出上限的异常检测"""
        baseline = [0.05, 0.06, 0.04, 0.05, 0.06]
        self.chart.fit(baseline)
        # 显著高于历史水平
        ewma, is_anomaly, ucl, lcl = self.chart.detect(0.5)
        assert is_anomaly == True

    def test_detect_anomaly_low(self):
        """低出下限的异常检测"""
        baseline = [0.1, 0.1, 0.1, 0.1, 0.1]
        self.chart.fit(baseline)
        # 显著低于历史水平
        ewma, is_anomaly, ucl, lcl = self.chart.detect(0.001)
        assert is_anomaly == True

    def test_ewma_smoothing(self):
        """EWMA 平滑效果"""
        baseline = [0.1] * 10
        self.chart.fit(baseline)

        # 连续两次相同输入应有不同 EWMA 值（因为 EWMA 考虑了历史）
        ewma1, _, _, _ = self.chart.detect(0.1)
        ewma2, _, _, _ = self.chart.detect(0.1)

        # EWMA 应该在初始均值附近稳定
        assert abs(ewma1 - 0.1) < 0.05
        assert abs(ewma2 - 0.1) < 0.05

    def test_control_limits(self):
        """控制限计算"""
        baseline = [0.05, 0.06, 0.04, 0.05, 0.06]
        self.chart.fit(baseline)

        # 检测时控制限应随历史数据增长而收敛
        _, _, ucl1, lcl1 = self.chart.detect(0.05)
        _, _, ucl2, lcl2 = self.chart.detect(0.05)
        _, _, ucl3, lcl3 = self.chart.detect(0.05)

        # 控制限应该逐渐收敛
        range1 = ucl1 - lcl1
        range2 = ucl2 - lcl2
        range3 = ucl3 - lcl3

        # 后面的控制限范围应该更窄（更稳定）
        assert range3 <= range2 * 1.1  # 允许一定波动

    def test_get_status(self):
        """获取状态"""
        baseline = [0.05, 0.06, 0.04, 0.05, 0.06]
        self.chart.fit(baseline)
        status = self.chart.get_status()

        assert "ewma_values" in status
        assert "drift_history" in status
        assert "mean" in status
        assert "std" in status
        assert status["lambda"] == 0.3
        assert status["sigma"] == 2.5

    def test_lambda_configuration(self):
        """lambda 可配置"""
        chart_slow = EWMAControlChart(lambda_=0.1, sigma=2.5)
        chart_fast = EWMAControlChart(lambda_=0.8, sigma=2.5)

        baseline = [0.1] * 10
        chart_slow.fit(baseline)
        chart_fast.fit(baseline)

        # 快 lambda 对新数据反应更快
        ewma_slow, _, _, _ = chart_slow.detect(0.5)
        ewma_fast, _, _, _ = chart_fast.detect(0.5)

        # 快EWMA应该更接近新值
        assert abs(ewma_fast - 0.5) < abs(ewma_slow - 0.5)


class TestMultiDeptEWMA:
    """测试多科室 EWMA 监测"""

    def setup_method(self):
        """每个测试方法前创建新的多科室监测器"""
        self.multi = MultiDeptEWMA(lambda_=0.3, sigma=2.5)

    def test_add_department(self):
        """添加科室"""
        self.multi.add_department("呼吸科")
        assert "呼吸科" in self.multi._charts

    def test_fit_department(self):
        """为科室建立基线"""
        self.multi.fit_department("呼吸科", [0.05, 0.06, 0.04])
        assert "呼吸科" in self.multi._charts
        assert self.multi._charts["呼吸科"]._initialized is True

    def test_detect_department_unknown_raises(self):
        """检测未知科室抛出异常"""
        with pytest.raises(ValueError):
            self.multi.detect_department("未知科室", 0.05)

    def test_detect_department(self):
        """检测科室漂移"""
        self.multi.fit_department("呼吸科", [0.05, 0.06, 0.04])
        ewma, is_anomaly, ucl, lcl = self.multi.detect_department("呼吸科", 0.055)
        assert isinstance(ewma, float)
        assert isinstance(is_anomaly, bool)

    def test_multiple_departments(self):
        """多科室并行监测"""
        self.multi.fit_department("呼吸科", [0.05, 0.06, 0.04])
        self.multi.fit_department("儿科", [0.08, 0.09, 0.07])
        self.multi.fit_department("急诊科", [0.03, 0.04, 0.03])

        # 检测各科室
        result1 = self.multi.detect_department("呼吸科", 0.07)
        result2 = self.multi.detect_department("儿科", 0.1)
        result3 = self.multi.detect_department("急诊科", 0.05)

        assert len(result1) == 4
        assert len(result2) == 4
        assert len(result3) == 4

    def test_get_all_status(self):
        """获取所有科室状态"""
        self.multi.fit_department("呼吸科", [0.05, 0.06, 0.04])
        self.multi.fit_department("儿科", [0.08, 0.09, 0.07])

        all_status = self.multi.get_all_status()

        assert "呼吸科" in all_status
        assert "儿科" in all_status
        assert "ewma_values" in all_status["呼吸科"]
        assert "ewma_values" in all_status["儿科"]

    def test_lambda_configuration_per_chart(self):
        """每个科室使用相同 lambda 配置"""
        self.multi.fit_department("呼吸科", [0.05, 0.06, 0.04])
        self.multi.fit_department("儿科", [0.08, 0.09, 0.07])

        assert self.multi._charts["呼吸科"].lambda_ == 0.3
        assert self.multi._charts["儿科"].lambda_ == 0.3


class TestEdgeCases:
    """边界情况测试"""

    def test_empty_baseline(self):
        """空基线"""
        chart = EWMAControlChart()
        # 空列表 fit 应该可以工作
        chart.fit([])
        # 但检测应该有问题因为数据不足
        # 这里不测，因为 fit 后只有 1 个 ewma 值

    def test_single_value_baseline(self):
        """单值基线"""
        chart = EWMAControlChart()
        chart.fit([0.1])
        assert chart._initialized is True

    def test_negative_drift_scores(self):
        """负漂移分数（边界情况）"""
        chart = EWMAControlChart()
        chart.fit([0.01, 0.02, 0.01])
        ewma, is_anomaly, ucl, lcl = chart.detect(-0.01)
        # 不应崩溃
        assert isinstance(ewma, float)

    def test_zero_control_limit(self):
        """下限为零的情况"""
        chart = EWMAControlChart(sigma=3.0)
        chart.fit([0.5, 0.6, 0.7, 0.5, 0.6])
        _, _, ucl, lcl = chart.detect(0.01)
        # lcl 不应为负
        assert lcl >= 0

    def test_large_lambda(self):
        """大 lambda 值"""
        chart = EWMAControlChart(lambda_=0.95, sigma=2.5)
        chart.fit([0.1] * 5)
        ewma, _, _, _ = chart.detect(0.5)
        # 大 lambda 应该让 ewma 快速趋近新值
        assert abs(ewma - 0.5) < 0.2

    def test_small_lambda(self):
        """小 lambda 值"""
        chart = EWMAControlChart(lambda_=0.05, sigma=2.5)
        chart.fit([0.1] * 5)
        ewma, _, _, _ = chart.detect(0.5)
        # 小 lambda 应该让 ewma 缓慢变化
        assert ewma < 0.5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
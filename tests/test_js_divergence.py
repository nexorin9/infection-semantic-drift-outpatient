"""
JS-divergence漂移检测引擎测试
"""

import numpy as np
import pytest
from src.js_divergence import js_divergence, js_divergence_sqrt, JSDriftDetector


class TestJSDivergence:
    """测试 JS divergence 计算"""

    def test_identical_distributions(self):
        """相同分布的JS divergence为0"""
        p = np.array([0.25, 0.25, 0.25, 0.25])
        assert js_divergence(p, p) == pytest.approx(0.0, abs=1e-6)

    def test_different_distributions(self):
        """不同分布的JS divergence大于0"""
        p = np.array([0.5, 0.3, 0.2])
        q = np.array([0.2, 0.3, 0.5])
        result = js_divergence(p, q)
        assert result > 0

    def test_symmetry(self):
        """JS divergence是对称的"""
        p = np.array([0.3, 0.4, 0.3])
        q = np.array([0.5, 0.2, 0.3])
        assert js_divergence(p, q) == pytest.approx(js_divergence(q, p), abs=1e-6)

    def test_normalization(self):
        """输入归一化后结果一致"""
        p = np.array([1.0, 2.0, 3.0])
        q = np.array([2.0, 4.0, 6.0])  # 是p的2倍
        result = js_divergence(p, q)
        assert result < 0.01  # 归一化后应接近0

    def test_bounded(self):
        """JS divergence值在[0, 1]范围内"""
        p = np.array([0.1, 0.9])
        q = np.array([0.9, 0.1])
        result = js_divergence(p, q)
        assert 0 <= result <= 1


class TestJSDivergenceSqrt:
    """测试 JS divergence 平方根"""

    def test_sqrt_non_negative(self):
        """平方根非负"""
        p = np.array([0.3, 0.7])
        q = np.array([0.7, 0.3])
        result = js_divergence_sqrt(p, q)
        assert result >= 0

    def test_sqrt_greater_than_js(self):
        """平方根 >= 原始值（因为原始值<1）"""
        p = np.array([0.3, 0.7])
        q = np.array([0.7, 0.3])
        sqrt_result = js_divergence_sqrt(p, q)
        raw_result = js_divergence(p, q)
        assert sqrt_result >= raw_result


class TestJSDriftDetector:
    """测试 JS 漂移检测器"""

    def setup_method(self):
        """每个测试方法前创建新的检测器"""
        self.detector = JSDriftDetector(threshold=0.1)

    def test_set_baseline(self):
        """测试基线设置"""
        baseline = np.array([0.2, 0.3, 0.5])
        self.detector.set_baseline(baseline)
        # 内部归一化后存储
        assert self.detector._baseline is not None

    def test_detect_without_baseline_raises(self):
        """未设置基线时检测抛出异常"""
        with pytest.raises(RuntimeError):
            self.detector.detect(np.array([0.3, 0.3, 0.4]))

    def test_detect_no_drift(self):
        """无漂移时 is_drift=False"""
        baseline = np.array([0.25, 0.25, 0.25, 0.25])
        self.detector.set_baseline(baseline)
        current = np.array([0.26, 0.24, 0.26, 0.24])
        score, is_drift, words = self.detector.detect(current)
        assert is_drift == False

    def test_detect_with_drift(self):
        """有明显漂移时 is_drift=True"""
        baseline = np.array([0.5, 0.3, 0.2])
        self.detector.set_baseline(baseline)
        current = np.array([0.1, 0.2, 0.7])  # 显著不同
        score, is_drift, words = self.detector.detect(current)
        assert is_drift == True
        assert score > 0.1

    def test_drift_words_returned(self):
        """检测返回漂移词汇"""
        baseline = np.array([0.5, 0.3, 0.2])
        self.detector.set_baseline(baseline)
        current = np.array([0.1, 0.2, 0.7])
        score, is_drift, words = self.detector.detect(current)
        assert len(words) > 0

    def test_history_tracking(self):
        """漂移历史被跟踪"""
        baseline = np.array([0.25, 0.25, 0.25, 0.25])
        self.detector.set_baseline(baseline)

        for _ in range(3):
            current = np.random.dirichlet([1, 1, 1, 1])
            self.detector.detect(current)

        history = self.detector.get_history()
        assert len(history) == 3

    def test_update_baseline(self):
        """测试基线更新"""
        baseline = np.array([0.5, 0.3, 0.2])
        self.detector.set_baseline(baseline)

        new_baseline = np.array([0.3, 0.4, 0.3])
        self.detector.update_baseline(new_baseline, alpha=0.3)

        # 基线应该已经更新
        assert self.detector._baseline is not None

    def test_sliding_window_comparison(self):
        """滑动窗口比较逻辑"""
        # 设置初始基线
        initial = np.array([0.4, 0.4, 0.2])
        self.detector.set_baseline(initial)

        # 模拟滑动窗口数据
        window1 = np.array([0.38, 0.42, 0.20])
        score1, _, _ = self.detector.detect(window1)

        window2 = np.array([0.20, 0.30, 0.50])
        score2, _, _ = self.detector.detect(window2)

        # window2应该比window1漂移更多
        assert score2 > score1

    def test_zero_elements_handling(self):
        """零元素处理"""
        p = np.array([0.5, 0.5, 0.0])
        q = np.array([0.5, 0.5, 0.0])
        result = js_divergence(p, q)
        assert result == pytest.approx(0.0, abs=1e-6)

    def test_threshold_configuration(self):
        """阈值可配置"""
        detector_high = JSDriftDetector(threshold=0.5)
        detector_low = JSDriftDetector(threshold=0.01)

        baseline = np.array([0.25, 0.25, 0.25, 0.25])
        detector_high.set_baseline(baseline)
        detector_low.set_baseline(baseline)

        current = np.array([0.35, 0.35, 0.15, 0.15])

        _, is_drift_high, _ = detector_high.detect(current)
        _, is_drift_low, _ = detector_low.detect(current)

        # 高阈值不应判为漂移，低阈值应判为漂移
        assert is_drift_high == False
        assert is_drift_low == True


class TestEdgeCases:
    """边界情况测试"""

    def test_empty_distribution(self):
        """空分布处理"""
        p = np.array([0.0, 0.0, 0.0])
        q = np.array([0.33, 0.33, 0.34])
        # 应该不抛出异常（被clip处理）
        result = js_divergence(p, q)
        assert result >= 0

    def test_single_element(self):
        """单元素分布"""
        p = np.array([1.0])
        q = np.array([1.0])
        assert js_divergence(p, q) == pytest.approx(0.0, abs=1e-6)

    def test_large_arrays(self):
        """大数组处理"""
        p = np.random.rand(1000)
        q = np.random.rand(1000)
        result = js_divergence(p, q)
        assert 0 <= result <= 1

    def test_very_small_values(self):
        """非常小的值处理"""
        p = np.array([1e-10, 1e-10, 1.0])
        q = np.array([1e-10, 1e-10, 1.0])
        assert js_divergence(p, q) == pytest.approx(0.0, abs=1e-6)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
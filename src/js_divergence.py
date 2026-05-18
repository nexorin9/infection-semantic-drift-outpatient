"""
Jensen-Shannon divergence 漂移检测引擎。
"""

import logging
import numpy as np
from typing import List, Optional, Tuple

logger = logging.getLogger(__name__)


def js_divergence(p: np.ndarray, q: np.ndarray) -> float:
    """
    计算两个概率分布之间的Jensen-Shannon divergence。
    返回值范围 [0, 1]，0表示分布完全相同。
    """
    # 确保归一化
    p = np.array(p, dtype=np.float64)
    q = np.array(q, dtype=np.float64)

    p = p / (p.sum() + 1e-10)
    q = q / (q.sum() + 1e-10)

    # 避免log(0)
    p = np.clip(p, 1e-10, 1.0)
    q = np.clip(q, 1e-10, 1.0)

    m = 0.5 * (p + q)

    kl_pm = np.sum(p * np.log(p / m))
    kl_qm = np.sum(q * np.log(q / m))

    return 0.5 * kl_pm + 0.5 * kl_qm


def js_divergence_sqrt(p: np.ndarray, q: np.ndarray) -> float:
    """JS divergence 的平方根（对称且满足三角不等式）"""
    return np.sqrt(js_divergence(p, q))


class JSDriftDetector:
    """JS漂移检测器"""

    def __init__(self, threshold: float = 0.1):
        self.threshold = threshold
        self._baseline: Optional[np.ndarray] = None
        self._history: List[float] = []

    def set_baseline(self, baseline: np.ndarray):
        """设置历史基线分布"""
        self._baseline = baseline / (baseline.sum() + 1e-10)

    def detect(self, current: np.ndarray) -> Tuple[float, bool, List[Tuple[str, float]]]:
        """
        检测漂移。

        Returns:
            (drift_score, is_drift, drift_words)
            drift_score: JS divergence值
            is_drift: 是否超过阈值
            drift_words: 漂移方向（哪些词在漂移）
        """
        if self._baseline is None:
            raise RuntimeError("未设置基线分布，请先调用 set_baseline()")

        current = current / (current.sum() + 1e-10)

        drift_score = js_divergence_sqrt(self._baseline, current)
        self._history.append(float(drift_score))

        is_drift = drift_score > self.threshold

        # 计算漂移词汇（差异最大的词）
        diff = np.abs(current - self._baseline)
        top_indices = np.argsort(diff)[-10:][::-1]
        drift_words = [(f"词_{i}", float(diff[i])) for i in top_indices]

        return float(drift_score), is_drift, drift_words

    def update_baseline(self, new_distribution: np.ndarray, alpha: float = 0.3):
        """指数加权更新基线"""
        new_distribution = new_distribution / (new_distribution.sum() + 1e-10)
        if self._baseline is None:
            self._baseline = new_distribution
        else:
            self._baseline = alpha * new_distribution + (1 - alpha) * self._baseline

    def get_history(self) -> List[float]:
        """获取漂移历史"""
        return self._history.copy()
"""
EWMA 控制图引擎：建立历史基线，检测异常。
"""

import logging
import numpy as np
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class EWMAControlChart:
    """EWMA控制图"""

    def __init__(self, lambda_: float = 0.3, sigma: float = 2.5):
        """
        Args:
            lambda_: EWMA平滑系数 (0 < lambda <= 1)
            sigma: 控制限倍数 (通常 2.5 或 3.0)
        """
        self.lambda_ = lambda_
        self.sigma = sigma
        self._ewma_values: List[float] = []
        self._drift_history: List[float] = []
        self._mean: Optional[float] = None
        self._std: Optional[float] = None
        self._initialized = False

    def fit(self, drift_scores: List[float]):
        """从历史漂移分数建立基线"""
        self._drift_history = drift_scores.copy()
        if len(drift_scores) < 3:
            self._mean = np.mean(drift_scores)
            self._std = np.std(drift_scores) if len(drift_scores) > 1 else 0.1
        else:
            self._mean = np.mean(drift_scores)
            self._std = np.std(drift_scores)

        # 初始化EWMA为均值
        self._ewma_values = [self._mean]
        self._initialized = True

    def detect(self, new_drift: float) -> Tuple[float, bool, float, float]:
        """
        检测新的漂移分数是否异常。

        Returns:
            (ewma_value, is_anomaly, ucl, lcl)
            ewma_value: EWMA值
            is_anomaly: 是否超出控制限
            ucl: 上控制限
            lcl: 下控制限
        """
        if not self._initialized:
            raise RuntimeError("EWMA控制图未初始化，请先调用 fit()")

        # 更新EWMA
        prev_ewma = self._ewma_values[-1]
        ewma = self.lambda_ * new_drift + (1 - self.lambda_) * prev_ewma
        self._ewma_values.append(ewma)
        self._drift_history.append(new_drift)

        # 计算控制限
        n = len(self._drift_history)
        # EWMA控制限公式: UCL = mean + sigma * std * sqrt(lambda / (2 - lambda) * (1 - (1 - lambda)^(2n)))
        factor = np.sqrt(self.lambda_ / (2 - self.lambda_) * (1 - (1 - self.lambda_) ** (2 * n)))
        ucl = self._mean + self.sigma * self._std * factor
        lcl = max(0, self._mean - self.sigma * self._std * factor)  # 下限不能为负

        is_anomaly = new_drift > ucl or new_drift < lcl

        return float(ewma), bool(is_anomaly), float(ucl), float(lcl)

    def get_status(self) -> Dict:
        """获取当前控制图状态"""
        return {
            "ewma_values": self._ewma_values.copy(),
            "drift_history": self._drift_history.copy(),
            "mean": float(self._mean) if self._mean else None,
            "std": float(self._std) if self._std else None,
            "lambda": self.lambda_,
            "sigma": self.sigma
        }


class MultiDeptEWMA:
    """多科室并行EWMA监测"""

    def __init__(self, lambda_: float = 0.3, sigma: float = 2.5):
        self.lambda_ = lambda_
        self.sigma = sigma
        self._charts: Dict[str, EWMAControlChart] = {}

    def add_department(self, dept: str):
        """添加科室"""
        if dept not in self._charts:
            self._charts[dept] = EWMAControlChart(self.lambda_, self.sigma)

    def fit_department(self, dept: str, drift_scores: List[float]):
        """为科室建立基线"""
        if dept not in self._charts:
            self.add_department(dept)
        self._charts[dept].fit(drift_scores)

    def detect_department(self, dept: str, drift: float) -> Tuple[float, bool, float, float]:
        """检测科室漂移"""
        if dept not in self._charts:
            raise ValueError(f"未知科室: {dept}")
        return self._charts[dept].detect(drift)

    def get_all_status(self) -> Dict[str, Dict]:
        """获取所有科室状态"""
        return {dept: chart.get_status() for dept, chart in self._charts.items()}
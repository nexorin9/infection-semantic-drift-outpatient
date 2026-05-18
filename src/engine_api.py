"""
Python分析引擎API封装：提供统一接口供TypeScript CLI和Web调用。
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .data_adapter import DataAdapter
from .nlp_engine import NLPEngine
from .js_divergence import JSDriftDetector
from .ewma_engine import MultiDeptEWMA
from .alert_engine import AlertEngine, AlertLevel
from .config_loader import ConfigLoader

logger = logging.getLogger(__name__)


class DriftAnalysisResult:
    """漂移分析结果"""

    def __init__(
        self,
        department: str,
        drift_score: float,
        is_drift: bool,
        drift_words: List[Tuple[str, float]],
        ewma_value: Optional[float] = None,
        is_anomaly: Optional[bool] = None,
        ucl: Optional[float] = None,
        lcl: Optional[float] = None,
        alert_level: Optional[str] = None
    ):
        self.department = department
        self.drift_score = drift_score
        self.is_drift = is_drift
        self.drift_words = drift_words
        self.ewma_value = ewma_value
        self.is_anomaly = is_anomaly
        self.ucl = ucl
        self.lcl = lcl
        self.alert_level = alert_level

    def to_dict(self) -> dict:
        return {
            "department": self.department,
            "drift_score": round(self.drift_score, 4),
            "is_drift": self.is_drift,
            "drift_words": [
                {"word": w, "score": round(s, 4)}
                for w, s in self.drift_words
            ],
            "ewma_value": round(self.ewma_value, 4) if self.ewma_value else None,
            "is_anomaly": self.is_anomaly,
            "ucl": round(self.ucl, 4) if self.ucl else None,
            "lcl": round(self.lcl, 4) if self.lcl else None,
            "alert_level": self.alert_level
        }


class EngineAPI:
    """分析引擎API封装"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.config: Optional[ConfigLoader] = None
        self.data_adapter: Optional[DataAdapter] = None
        self.nlp_engine: Optional[NLPEngine] = None
        self.drift_detectors: Dict[str, JSDriftDetector] = {}
        self.ewma_charts: Optional[MultiDeptEWMA] = None
        self.alert_engine: Optional[AlertEngine] = None
        self._baseline_fitted = False

    def initialize(self, config_path: Optional[str] = None) -> bool:
        """初始化引擎组件"""
        try:
            # 加载配置
            if config_path:
                self.config_path = config_path
            if self.config_path:
                self.config = ConfigLoader(self.config_path)
            else:
                self.config = ConfigLoader("config.yaml")

            # 验证配置
            errors = self.config.validate()
            if errors:
                logger.warning(f"配置验证失败: {errors}")

            # 初始化数据适配器
            data_path = self.config.get_data_path()
            self.data_adapter = DataAdapter(data_path, self.config_path)

            # 初始化NLP引擎
            medical_dict_path = self.config.get_medical_dict_path()
            self.nlp_engine = NLPEngine(medical_dict_path if Path(medical_dict_path).exists() else None)

            # 初始化告警引擎
            thresholds = self.config.get_alert_thresholds()
            self.alert_engine = AlertEngine(
                info_threshold=thresholds["info"],
                warning_threshold=thresholds["warning"],
                critical_threshold=thresholds["critical"]
            )

            # 初始化EWMA图表
            lambda_ = self.config.get_ewma_lambda()
            sigma = self.config.get_ewma_sigma()
            self.ewma_charts = MultiDeptEWMA(lambda_=lambda_, sigma=sigma)

            logger.info("引擎API初始化成功")
            return True

        except Exception as e:
            logger.error(f"引擎初始化失败: {e}")
            return False

    def fit_baseline(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> bool:
        """建立历史基线"""
        if not self.data_adapter or not self.nlp_engine:
            raise RuntimeError("引擎未初始化，请先调用 initialize()")

        try:
            # 默认使用最近7天作为基线
            if not end_date:
                end_date = datetime.now().strftime("%Y-%m-%d")
            if not start_date:
                start_date = (datetime.now() - timedelta(days=self.config.get_baseline_days())).strftime("%Y-%m-%d")

            # 加载数据
            df = self.data_adapter.get_data_by_date_range(start_date, end_date)

            # 按科室建立基线
            departments = df['department'].unique()
            for dept in departments:
                dept_data = df[df['department'] == dept]['chief_complaint'].tolist()
                if not dept_data:
                    continue

                # 计算词频分布作为基线
                baseline_dist = self.nlp_engine.get_word_frequency_distribution(dept_data)

                # 初始化漂移检测器
                detector = JSDriftDetector(threshold=0.1)
                baseline_vector = self._dist_to_vector(baseline_dist)
                detector.set_baseline(baseline_vector)
                self.drift_detectors[dept] = detector

                # 建立EWMA基线（用零作为初始漂移分数）
                self.ewma_charts.add_department(dept)
                self.ewma_charts.fit_department(dept, [0.0, 0.0, 0.0])  # 初始基线

            self._baseline_fitted = True
            logger.info(f"基线建立成功: {len(departments)} 个科室")
            return True

        except Exception as e:
            logger.error(f"基线建立失败: {e}")
            return False

    def analyze_drift(
        self,
        department: Optional[str] = None,
        date_range: Optional[Tuple[str, str]] = None
    ) -> List[DriftAnalysisResult]:
        """
        分析漂移。

        Args:
            department: 科室名称，若为None则分析所有科室
            date_range: (start_date, end_date) 元组

        Returns:
            漂移分析结果列表
        """
        if not self._baseline_fitted:
            # 自动拟合基线
            self.fit_baseline()

        if not self.data_adapter or not self.nlp_engine:
            raise RuntimeError("引擎未初始化")

        results = []

        try:
            # 确定日期范围
            if not date_range:
                end_date = datetime.now().strftime("%Y-%m-%d")
                start_date = (datetime.now() - timedelta(days=self.config.get_current_days())).strftime("%Y-%m-%d")
            else:
                start_date, end_date = date_range

            # 获取分析数据
            df = self.data_adapter.get_data_by_date_range(start_date, end_date)

            # 确定要分析的科室
            if department:
                departments = [department]
            else:
                departments = df['department'].unique()

            for dept in departments:
                if dept not in self.drift_detectors:
                    continue

                dept_data = df[df['department'] == dept]['chief_complaint'].tolist()
                if not dept_data:
                    continue

                # 计算当前词频分布
                current_dist = self.nlp_engine.get_word_frequency_distribution(dept_data)
                current_vector = self._dist_to_vector(current_dist)

                # 检测漂移
                detector = self.drift_detectors[dept]
                drift_score, is_drift, drift_words = detector.detect(current_vector)

                # EWMA检测
                ewma_value, is_anomaly, ucl, lcl = self.ewma_charts.detect_department(dept, drift_score)

                # 告警检测
                alert = self.alert_engine.create_alert(dept, drift_score, drift_words)

                result = DriftAnalysisResult(
                    department=dept,
                    drift_score=drift_score,
                    is_drift=is_drift,
                    drift_words=drift_words,
                    ewma_value=ewma_value,
                    is_anomaly=is_anomaly,
                    ucl=ucl,
                    lcl=lcl,
                    alert_level=alert.level.value if alert else None
                )
                results.append(result)

            return results

        except Exception as e:
            logger.error(f"漂移分析失败: {e}")
            return []

    def _dist_to_vector(self, dist: Dict[str, float]) -> Any:
        """将词频分布转换为numpy向量"""
        import numpy as np
        if not self.nlp_engine._feature_names:
            # 如果没有拟合，使用分布中的词
            words = list(dist.keys())
            return np.array([dist.get(w, 0.0) for w in words])
        return np.array([dist.get(w, 0.0) for w in self.nlp_engine._feature_names])

    def get_ewma_status(self) -> Dict[str, Dict]:
        """获取所有科室的EWMA状态"""
        if not self.ewma_charts:
            return {}
        return self.ewma_charts.get_all_status()

    def get_alerts(self, level: Optional[str] = None) -> List[Dict]:
        """获取告警列表"""
        if not self.alert_engine:
            return []

        if level:
            try:
                alert_level = AlertLevel[level.upper()]
                alerts = self.alert_engine.get_alerts_by_level(alert_level)
            except KeyError:
                alerts = self.alert_engine.get_history()
        else:
            alerts = self.alert_engine.get_history()

        return [alert.to_dict() for alert in alerts]

    def to_json(self) -> str:
        """输出分析结果为JSON格式"""
        results = self.analyze_drift()
        return json.dumps({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "results": [r.to_dict() for r in results],
            "ewma_status": self.get_ewma_status(),
            "alerts": self.get_alerts()
        }, ensure_ascii=False, indent=2)


def create_engine(config_path: Optional[str] = None) -> EngineAPI:
    """创建引擎API实例（便捷函数）"""
    engine = EngineAPI(config_path)
    engine.initialize()
    return engine
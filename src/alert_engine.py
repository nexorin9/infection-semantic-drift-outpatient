"""
告警规则引擎：分级告警、告警历史、告警聚合。
"""

import logging
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from enum import Enum

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """告警级别"""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class Alert:
    """告警对象"""

    def __init__(
        self,
        level: AlertLevel,
        department: str,
        message: str,
        drift_score: float,
        drift_words: List[Tuple[str, float]],
        timestamp: Optional[str] = None
    ):
        self.level = level
        self.department = department
        self.message = message
        self.drift_score = drift_score
        self.drift_words = drift_words
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.alert_id = f"{department}_{self.timestamp}"

    def to_dict(self) -> dict:
        return {
            "level": self.level.value,
            "department": self.department,
            "message": self.message,
            "drift_score": self.drift_score,
            "drift_words": self.drift_words,
            "timestamp": self.timestamp,
            "alert_id": self.alert_id
        }


class AlertEngine:
    """告警规则引擎"""

    def __init__(
        self,
        info_threshold: float = 0.05,
        warning_threshold: float = 0.10,
        critical_threshold: float = 0.20
    ):
        self.info_threshold = info_threshold
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self._history: List[Alert] = []
        self._last_alerts: Dict[str, Alert] = {}  # 用于告警去重

    def determine_level(self, drift_score: float) -> AlertLevel:
        """根据漂移分数确定告警级别"""
        if drift_score >= self.critical_threshold:
            return AlertLevel.CRITICAL
        elif drift_score >= self.warning_threshold:
            return AlertLevel.WARNING
        elif drift_score >= self.info_threshold:
            return AlertLevel.INFO
        else:
            return AlertLevel.INFO  # 低于阈值仍记录INFO

    def should_alert(self, department: str, drift_score: float) -> bool:
        """检查是否应该告警（用于去重）"""
        key = f"{department}_{int(time.time() // 3600)}"  # 每小时去重一次
        if key in self._last_alerts:
            last = self._last_alerts[key]
            if abs(last.drift_score - drift_score) < 0.01:
                return False  # 相似告警已发出
        return True

    def create_alert(
        self,
        department: str,
        drift_score: float,
        drift_words: List[Tuple[str, float]],
        skip_dedup: bool = False
    ) -> Optional[Alert]:
        """创建告警"""
        if not skip_dedup and not self.should_alert(department, drift_score):
            return None

        level = self.determine_level(drift_score)

        # 生成消息
        word_summary = ", ".join([f"{w[0]}({w[1]:.3f})" for w in drift_words[:3]])
        message = f"{department}科室检测到语义漂移，分数={drift_score:.4f}，漂移词汇: {word_summary}"

        alert = Alert(level, department, message, drift_score, drift_words)
        self._history.append(alert)

        key = f"{department}_{int(time.time() // 3600)}"
        self._last_alerts[key] = alert

        return alert

    def get_alerts_by_level(self, level: AlertLevel) -> List[Alert]:
        """按级别获取告警"""
        return [a for a in self._history if a.level == level]

    def get_recent_alerts(self, hours: int = 24) -> List[Alert]:
        """获取最近N小时的告警"""
        # 简化：返回所有告警
        return self._history.copy()

    def get_department_alerts(self, department: str) -> List[Alert]:
        """获取某科室的告警"""
        return [a for a in self._history if a.department == department]

    def aggregate_alerts(self, alerts: List[Alert]) -> Dict[str, List[Alert]]:
        """聚合同类告警"""
        result: Dict[str, List[Alert]] = {}
        for alert in alerts:
            key = f"{alert.department}_{alert.level.value}"
            if key not in result:
                result[key] = []
            result[key].append(alert)
        return result

    def get_history(self) -> List[Alert]:
        """获取告警历史"""
        return self._history.copy()
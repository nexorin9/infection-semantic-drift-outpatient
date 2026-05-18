"""
配置加载器：从 config.yaml 加载配置，支持热更新。
"""

import os
import yaml
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional


logger = logging.getLogger(__name__)


class ConfigLoader:
    """配置文件加载器"""

    _instance: Optional['ConfigLoader'] = None

    def __init__(self, config_path: str):
        self.config_path = Path(config_path)
        self._config: Dict[str, Any] = {}
        self._last_modified: float = 0
        self._load()

    @classmethod
    def get_instance(cls, config_path: Optional[str] = None) -> 'ConfigLoader':
        """获取单例实例"""
        if cls._instance is None:
            if config_path is None:
                raise ValueError("首次调用需要提供 config_path")
            cls._instance = cls(config_path)
        return cls._instance

    @classmethod
    def reset_instance(cls):
        """重置单例（用于测试）"""
        cls._instance = None

    def _load(self):
        """加载配置文件"""
        if not self.config_path.exists():
            logger.warning(f"配置文件不存在: {self.config_path}，使用默认配置")
            self._config = self._get_default_config()
            return

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self._config = yaml.safe_load(f) or {}
            self._last_modified = os.path.getmtime(self.config_path)
            logger.info(f"配置文件加载成功: {self.config_path}")
        except yaml.YAMLError as e:
            logger.error(f"配置文件解析失败: {e}，使用默认配置")
            self._config = self._get_default_config()

    def reload_if_modified(self) -> bool:
        """检查文件是否已修改，若是则重新加载"""
        if not self.config_path.exists():
            return False

        current_mtime = os.path.getmtime(self.config_path)
        if current_mtime > self._last_modified:
            logger.info("检测到配置文件已修改，重新加载...")
            self._load()
            return True
        return False

    def _get_default_config(self) -> Dict[str, Any]:
        """获取默认配置"""
        return {
            "data": {
                "outpatient_complaints": "data/outpatient_chief_complaints.csv",
                "infection_labels": "data/infection_labels.csv"
            },
            "departments": [
                "呼吸内科", "消化内科", "心内科", "神经内科",
                "儿科", "感染科", "急诊科", "门诊部"
            ],
            "window": {
                "baseline_days": 7,
                "current_days": 3
            },
            "ewma": {
                "lambda_": 0.3,
                "sigma": 2.5
            },
            "alert": {
                "info_threshold": 0.05,
                "warning_threshold": 0.10,
                "critical_threshold": 0.20,
                "dedup_window_minutes": 5
            },
            "nlp": {
                "medical_dict": "data/medical_terms.txt",
                "max_features": 5000
            },
            "logging": {
                "level": "INFO",
                "directory": "logs",
                "max_files": 10
            }
        }

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值，支持嵌套键（用点分隔）。

        示例：
            config.get("data.outpatient_complaints")
            config.get("ewma.lambda_")
        """
        keys = key.split('.')
        value = self._config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value

    def get_data_path(self) -> str:
        """获取门诊主诉数据路径"""
        return self.get("data.outpatient_complaints", "data/outpatient_chief_complaints.csv")

    def get_infection_labels_path(self) -> str:
        """获取院感标签数据路径"""
        return self.get("data.infection_labels", "data/infection_labels.csv")

    def get_departments(self) -> List[str]:
        """获取科室列表"""
        return self.get("departments", [
            "呼吸内科", "消化内科", "心内科", "神经内科",
            "儿科", "感染科", "急诊科", "门诊部"
        ])

    def get_baseline_days(self) -> int:
        """获取历史基线窗口天数"""
        return self.get("window.baseline_days", 7)

    def get_current_days(self) -> int:
        """获取当前检测窗口天数"""
        return self.get("window.current_days", 3)

    def get_ewma_lambda(self) -> float:
        """获取 EWMA 平滑系数"""
        return self.get("ewma.lambda_", 0.3)

    def get_ewma_sigma(self) -> float:
        """获取 EWMA 控制限倍数"""
        return self.get("ewma.sigma", 2.5)

    def get_alert_thresholds(self) -> Dict[str, float]:
        """获取告警阈值配置"""
        return {
            "info": self.get("alert.info_threshold", 0.05),
            "warning": self.get("alert.warning_threshold", 0.10),
            "critical": self.get("alert.critical_threshold", 0.20)
        }

    def get_dedup_window(self) -> int:
        """获取告警去重时间窗口（分钟）"""
        return self.get("alert.dedup_window_minutes", 5)

    def get_medical_dict_path(self) -> str:
        """获取医学术语词典路径"""
        return self.get("nlp.medical_dict", "data/medical_terms.txt")

    def get_max_features(self) -> int:
        """获取 TF-IDF 最大特征数"""
        return self.get("nlp.max_features", 5000)

    def get_log_level(self) -> str:
        """获取日志级别"""
        return self.get("logging.level", "INFO")

    def get_log_directory(self) -> str:
        """获取日志目录"""
        return self.get("logging.directory", "logs")

    def validate(self) -> List[str]:
        """
        验证配置有效性。

        Returns:
            错误列表，若为空则配置有效
        """
        errors = []

        # 检查数据文件路径
        data_path = Path(self.get_data_path())
        if not data_path.exists():
            # 相对路径时检查相对于项目根目录
            errors.append(f"数据文件不存在: {data_path}")

        # 检查 EWMA 参数
        lambda_ = self.get_ewma_lambda()
        if not (0 < lambda_ <= 1):
            errors.append(f"EWMA lambda 必须介于 0 和 1 之间，当前值: {lambda_}")

        sigma = self.get_ewma_sigma()
        if sigma <= 0:
            errors.append(f"EWMA sigma 必须大于 0，当前值: {sigma}")

        # 检查告警阈值
        thresholds = self.get_alert_thresholds()
        if thresholds["info"] >= thresholds["warning"]:
            errors.append("info_threshold 必须小于 warning_threshold")

        if thresholds["warning"] >= thresholds["critical"]:
            errors.append("warning_threshold 必须小于 critical_threshold")

        # 检查窗口参数
        baseline = self.get_baseline_days()
        current = self.get_current_days()
        if baseline <= 0 or current <= 0:
            errors.append("窗口天数必须大于 0")

        if current >= baseline:
            errors.append("current_days 必须小于 baseline_days")

        return errors

    def to_dict(self) -> Dict[str, Any]:
        """返回配置字典副本"""
        return self._config.copy()


# 便捷函数：获取全局配置实例
def get_config(config_path: Optional[str] = None) -> ConfigLoader:
    """获取配置加载器实例"""
    return ConfigLoader.get_instance(config_path)
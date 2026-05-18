"""
数据适配层：从 CSV 读取门诊主诉数据，按日期和科室分组。
"""

import logging
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional
import yaml

logger = logging.getLogger(__name__)


class DataAdapter:
    """门诊主诉数据适配器"""

    def __init__(self, data_path: str, config_path: Optional[str] = None):
        self.data_path = Path(data_path)
        self.config_path = config_path
        self.config = self._load_config() if config_path else {}
        self._df: Optional[pd.DataFrame] = None

    def _load_config(self) -> dict:
        """加载配置文件"""
        if not Path(self.config_path).exists():
            return {}
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f) or {}

    def load_data(self) -> pd.DataFrame:
        """加载CSV数据"""
        if not self.data_path.exists():
            raise FileNotFoundError(f"数据文件不存在: {self.data_path}")

        self._df = pd.read_csv(self.data_path, encoding='utf-8')
        self._validate_data()
        return self._df

    def _validate_data(self):
        """验证数据格式"""
        required_columns = ['date', 'patient_id', 'chief_complaint', 'department']
        missing = [col for col in required_columns if col not in self._df.columns]
        if missing:
            raise ValueError(f"数据缺少必要列: {missing}")

        # 日期格式验证
        self._df['date'] = pd.to_datetime(self._df['date'], errors='coerce')
        invalid_dates = self._df['date'].isna().sum()
        if invalid_dates > 0:
            raise ValueError(f"存在 {invalid_dates} 条无效日期记录")

        # 空值检查
        null_complaints = self._df['chief_complaint'].isna().sum()
        if null_complaints > 0:
            raise ValueError(f"存在 {null_complaints} 条主诉为空值记录")

        # 主诉字段空字符串检查
        empty_complaints = (self._df['chief_complaint'].astype(str).str.strip() == '').sum()
        if empty_complaints > 0:
            raise ValueError(f"存在 {empty_complaints} 条主诉为空字符串记录")

        # 边界检查：数据量限制
        max_records = self.config.get('data_validation', {}).get('max_records', 1000000)
        if len(self._df) > max_records:
            raise ValueError(f"数据量 {len(self._df)} 超过限制 {max_records}")

        # 边界检查：日期范围限制
        if self._df['date'].notna().any():
            min_date = self._df['date'].min()
            max_date = self._df['date'].max()
            max_days = self.config.get('data_validation', {}).get('max_days', 365)
            date_range = (max_date - min_date).days
            if date_range > max_days:
                raise ValueError(f"日期范围 {date_range} 天超过限制 {max_days} 天")

    def get_data_by_date_range(
        self,
        start_date: str,
        end_date: str
    ) -> pd.DataFrame:
        """按日期范围获取数据"""
        if self._df is None:
            self.load_data()

        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)
        return self._df[(self._df['date'] >= start) & (self._df['date'] <= end)]

    def get_data_by_department(self, department: str) -> pd.DataFrame:
        """按科室获取数据"""
        if self._df is None:
            self.load_data()
        return self._df[self._df['department'] == department]

    def get_departments(self) -> List[str]:
        """获取所有科室列表"""
        if self._df is None:
            self.load_data()
        return sorted(self._df['department'].unique().tolist())

    def get_daily_complaints(self, date: str) -> Dict[str, List[str]]:
        """获取某日各科室的主诉字典 {科室: [主诉列表]}"""
        if self._df is None:
            self.load_data()

        target_date = pd.to_datetime(date)
        df_day = self._df[self._df['date'] == target_date]

        result = {}
        for dept in df_day['department'].unique():
            result[dept] = df_day[df_day['department'] == dept]['chief_complaint'].tolist()

        return result

    def get_complaints_by_dept_date(
        self,
        department: str,
        start_date: str,
        end_date: str
    ) -> List[str]:
        """获取某科室在日期范围内的所有主诉"""
        if self._df is None:
            self.load_data()

        start = pd.to_datetime(start_date)
        end = pd.to_datetime(end_date)

        mask = (
            (self._df['department'] == department) &
            (self._df['date'] >= start) &
            (self._df['date'] <= end)
        )
        return self._df.loc[mask, 'chief_complaint'].tolist()
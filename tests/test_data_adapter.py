"""
数据适配层测试
"""

import pytest
import pandas as pd
from pathlib import Path
from src.data_adapter import DataAdapter
import tempfile
import os


class TestDataAdapter:
    """数据适配器测试类"""

    @pytest.fixture
    def sample_csv(self):
        """创建临时CSV测试文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("date,patient_id,chief_complaint,department\n")
            f.write("2026-05-01,P001,发热咳嗽,呼吸科\n")
            f.write("2026-05-01,P002,腹痛腹泻,消化科\n")
            f.write("2026-05-02,P003,头痛头晕,神经科\n")
            f.write("2026-05-02,P004,胸闷心悸,心内科\n")
            temp_path = f.name
        yield temp_path
        os.unlink(temp_path)

    @pytest.fixture
    def invalid_csv(self):
        """创建无效数据CSV测试文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("date,patient_id,chief_complaint,department\n")
            f.write("invalid-date,P001,发热咳嗽,呼吸科\n")
            f.write("2026-05-02,P002,腹痛腹泻,消化科\n")
            temp_path = f.name
        yield temp_path
        os.unlink(temp_path)

    def test_load_data_success(self, sample_csv):
        """测试CSV读取成功"""
        adapter = DataAdapter(sample_csv)
        df = adapter.load_data()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 4

    def test_load_data_file_not_found(self):
        """测试文件不存在"""
        adapter = DataAdapter("/nonexistent/path/data.csv")
        with pytest.raises(FileNotFoundError):
            adapter.load_data()

    def test_validate_data_missing_columns(self):
        """测试缺少必要列"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            f.write("date,patient_id,wrong_column\n")
            f.write("2026-05-01,P001,value\n")
            temp_path = f.name
        try:
            adapter = DataAdapter(temp_path)
            with pytest.raises(ValueError, match="数据缺少必要列"):
                adapter.load_data()
        finally:
            os.unlink(temp_path)

    def test_validate_data_invalid_dates(self, invalid_csv):
        """测试无效日期"""
        adapter = DataAdapter(invalid_csv)
        with pytest.raises(ValueError, match="存在 1 条无效日期记录"):
            adapter.load_data()

    def test_get_data_by_date_range(self, sample_csv):
        """测试日期范围筛选"""
        adapter = DataAdapter(sample_csv)
        adapter.load_data()
        result = adapter.get_data_by_date_range("2026-05-01", "2026-05-01")
        assert len(result) == 2

    def test_get_data_by_department(self, sample_csv):
        """测试科室筛选"""
        adapter = DataAdapter(sample_csv)
        adapter.load_data()
        result = adapter.get_data_by_department("呼吸科")
        assert len(result) == 1
        assert result.iloc[0]['chief_complaint'] == '发热咳嗽'

    def test_get_departments(self, sample_csv):
        """测试获取科室列表"""
        adapter = DataAdapter(sample_csv)
        adapter.load_data()
        depts = adapter.get_departments()
        assert isinstance(depts, list)
        assert len(depts) == 4
        assert '呼吸科' in depts
        assert '消化科' in depts

    def test_get_daily_complaints(self, sample_csv):
        """测试获取日主诉"""
        adapter = DataAdapter(sample_csv)
        adapter.load_data()
        result = adapter.get_daily_complaints("2026-05-01")
        assert isinstance(result, dict)
        assert '呼吸科' in result
        assert '发热咳嗽' in result['呼吸科']

    def test_get_complaints_by_dept_date(self, sample_csv):
        """测试科室日期组合查询"""
        adapter = DataAdapter(sample_csv)
        adapter.load_data()
        result = adapter.get_complaints_by_dept_date("呼吸科", "2026-05-01", "2026-05-02")
        assert isinstance(result, list)
        assert len(result) == 1

    def test_config_yaml_loading(self, sample_csv):
        """测试配置加载"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
            f.write("window_size: 7\n")
            f.write("threshold: 0.5\n")
            config_path = f.name
        try:
            adapter = DataAdapter(sample_csv, config_path=config_path)
            assert adapter.config.get('window_size') == 7
            assert adapter.config.get('threshold') == 0.5
        finally:
            os.unlink(config_path)

    def test_nonexistent_config(self, sample_csv):
        """测试不存在的配置文件"""
        adapter = DataAdapter(sample_csv, config_path="/nonexistent/config.yaml")
        assert adapter.config == {}
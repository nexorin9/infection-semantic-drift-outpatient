"""
NLP引擎测试
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.nlp_engine import NLPEngine


class TestNLPEngine:
    """NLP引擎测试类"""

    def test_init_without_dict(self):
        """测试无医学词典初始化"""
        nlp = NLPEngine()
        assert nlp is not None
        assert nlp._fitted is False

    def test_init_with_nonexistent_dict(self):
        """测试不存在医学词典路径"""
        nlp = NLPEngine(medical_dict_path="nonexistent.txt")
        assert nlp is not None

    def test_tokenize_basic(self):
        """测试基本分词功能"""
        nlp = NLPEngine()
        tokens = nlp._tokenize("发热咳嗽三天")
        assert len(tokens) > 0
        assert "发热" in tokens
        assert "咳嗽" in tokens

    def test_tokenize_empty(self):
        """测试空文本分词"""
        nlp = NLPEngine()
        tokens = nlp._tokenize("")
        assert tokens == []

    def test_get_word_frequency_distribution_normalized(self):
        """测试词频分布归一化"""
        nlp = NLPEngine()
        texts = ["发热咳嗽", "发热头痛"]
        dist = nlp.get_word_frequency_distribution(texts, normalize=True)

        total = sum(dist.values())
        assert abs(total - 1.0) < 0.001, f"词频分布未归一化: {total}"

    def test_get_word_frequency_distribution_unnormalized(self):
        """测试词频分布非归一化"""
        nlp = NLPEngine()
        texts = ["发热咳嗽", "发热头痛"]
        dist = nlp.get_word_frequency_distribution(texts, normalize=False)

        assert dist["发热"] == 2
        assert dist["咳嗽"] == 1
        assert dist["头痛"] == 1

    def test_fit_transform(self):
        """测试拟合并转换"""
        nlp = NLPEngine()
        texts = ["发热咳嗽三天", "腹痛腹泻一天", "头痛发热两天"]

        result = nlp.fit_transform(texts)
        assert result.shape[0] == 3  # 3个文档
        assert nlp._fitted is True

    def test_transform_before_fit(self):
        """测试未拟合时转换"""
        nlp = NLPEngine()
        texts = ["发热咳嗽三天"]

        with pytest.raises(RuntimeError, match="未拟合"):
            nlp.transform(texts)

    def test_transform_after_fit(self):
        """测试拟合后转换"""
        nlp = NLPEngine()
        texts = ["发热咳嗽三天", "腹痛腹泻一天"]

        nlp.fit(texts)
        result = nlp.transform(texts)
        assert result.shape[0] == 2

    def test_compute_distribution_from_window(self):
        """测试滑动窗口词频分布计算"""
        nlp = NLPEngine()
        texts = ["发热咳嗽", "发热头痛"]

        nlp.fit(texts)
        dist = nlp.compute_distribution_from_window(texts)

        assert dist is not None
        assert len(dist) > 0

    def test_compute_distribution_without_fit(self):
        """测试未拟合时计算分布"""
        nlp = NLPEngine()
        texts = ["发热咳嗽"]

        dist = nlp.compute_distribution_from_window(texts)
        # 未拟合时使用当前文本的词表
        assert dist is not None

    def test_get_top_words(self):
        """测试获取高频词"""
        nlp = NLPEngine()
        texts = ["发热咳嗽三天", "发热头痛两天", "发热腹泻一天"]

        top_words = nlp.get_top_words(texts, top_n=5)
        assert len(top_words) <= 5
        # 发热应该最高频
        assert top_words[0][0] == "发热"
        assert top_words[0][1] > 0

    def test_get_top_words_exceed_vocab(self):
        """测试获取高频词超出词汇量"""
        nlp = NLPEngine()
        texts = ["发热"]

        top_words = nlp.get_top_words(texts, top_n=20)
        assert len(top_words) <= 20

    def test_medical_terms_integration(self):
        """测试医学术语识别（模拟）"""
        nlp = NLPEngine()

        # 测试医学术语分词
        medical_text = "发热咳嗽三天腹痛腹泻一天"
        tokens = nlp._tokenize(medical_text)

        assert len(tokens) > 0

    def test_distribution_with_single_text(self):
        """测试单文本词频分布"""
        nlp = NLPEngine()
        texts = ["发热"]

        dist = nlp.get_word_frequency_distribution(texts, normalize=True)
        assert abs(dist.get("发热", 0) - 1.0) < 0.001

    def test_distribution_with_empty_list(self):
        """测试空文本列表"""
        nlp = NLPEngine()
        texts = []

        dist = nlp.get_word_frequency_distribution(texts, normalize=True)
        assert dist == {}

    def test_multiple_texts_word_count(self):
        """测试多文本词数统计"""
        nlp = NLPEngine()
        texts = ["发热咳嗽", "头痛"]

        dist = nlp.get_word_frequency_distribution(texts, normalize=False)
        assert sum(dist.values()) == 3  # 2+1

    def test_feature_names_after_fit(self):
        """测试拟合后特征名"""
        nlp = NLPEngine()
        texts = ["发热咳嗽", "头痛"]

        nlp.fit(texts)
        feature_names = nlp.get_top_words(texts)

        # 验证有特征
        assert len(feature_names) > 0
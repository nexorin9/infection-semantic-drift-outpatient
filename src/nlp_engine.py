"""
NLP引擎：中文分词 + TF-IDF向量化 + 词频分布计算。
"""

import logging
import jieba
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from typing import Dict, List, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


class NLPEngine:
    """门诊主诉NLP引擎"""

    def __init__(self, medical_dict_path: Optional[str] = None):
        # 配置医学术语词典
        if medical_dict_path and Path(medical_dict_path).exists():
            jieba.load_userdict(medical_dict_path)

        self.vectorizer = TfidfVectorizer(
            tokenizer=self._tokenize,
            lowercase=False,
            max_features=5000
        )
        self._fitted = False
        self._feature_names: List[str] = []

    def _validate_text(self, text: str) -> bool:
        """验证单条文本是否有效"""
        if not isinstance(text, str):
            return False
        stripped = text.strip()
        if not stripped:
            return False
        if len(stripped) > 10000:  # 单条主诉过长可能是异常数据
            return False
        return True

    def _tokenize(self, text: str) -> List[str]:
        """结巴分词"""
        if not self._validate_text(text):
            return []
        return [w.strip() for w in jieba.cut(text) if w.strip()]

    def fit(self, texts: List[str]):
        """拟合TF-IDF向量器"""
        valid_texts = [t for t in texts if self._validate_text(t)]
        if not valid_texts:
            raise ValueError("没有有效的文本数据用于拟合")
        self.vectorizer.fit(valid_texts)
        self._fitted = True
        self._feature_names = self.vectorizer.get_feature_names_out().tolist()

    def transform(self, texts: List[str]) -> np.ndarray:
        """TF-IDF向量化"""
        if not self._fitted:
            raise RuntimeError("NLP引擎未拟合，请先调用 fit()")
        valid_texts = [t for t in texts if self._validate_text(t)]
        if not valid_texts:
            return np.array([])
        return self.vectorizer.transform(valid_texts).toarray()

    def fit_transform(self, texts: List[str]) -> np.ndarray:
        """拟合并转换"""
        valid_texts = [t for t in texts if self._validate_text(t)]
        if not valid_texts:
            raise ValueError("没有有效的文本数据用于拟合并转换")
        result = self.vectorizer.fit_transform(valid_texts).toarray()
        self._fitted = True
        self._feature_names = self.vectorizer.get_feature_names_out().tolist()
        return result

    def get_word_frequency_distribution(
        self,
        texts: List[str],
        normalize: bool = True
    ) -> Dict[str, float]:
        """从文本列表计算词频分布"""
        # 过滤无效文本
        valid_texts = [t for t in texts if self._validate_text(t)]
        if not valid_texts:
            return {}

        word_counts: Dict[str, int] = {}
        total_words = 0

        for text in valid_texts:
            words = self._tokenize(text)
            total_words += len(words)
            for w in words:
                word_counts[w] = word_counts.get(w, 0) + 1

        if normalize and total_words > 0:
            return {w: c / total_words for w, c in word_counts.items()}
        return {w: float(c) for w, c in word_counts.items()}

    def compute_distribution_from_window(
        self,
        texts: List[str],
        feature_names: Optional[List[str]] = None
    ) -> np.ndarray:
        """计算滑动窗口内的词频分布向量"""
        dist = self.get_word_frequency_distribution(texts, normalize=True)

        if feature_names is None:
            feature_names = self._feature_names

        # 返回与feature_names对应的向量
        return np.array([dist.get(w, 0.0) for w in feature_names])

    def get_top_words(
        self,
        texts: List[str],
        top_n: int = 20
    ) -> List[Tuple[str, float]]:
        """获取最高频词"""
        dist = self.get_word_frequency_distribution(texts, normalize=True)
        sorted_words = sorted(dist.items(), key=lambda x: x[1], reverse=True)
        return sorted_words[:top_n]
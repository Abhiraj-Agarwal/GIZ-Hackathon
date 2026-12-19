"""Feature extraction: TF-IDF (word 1-2g + char 3-5g) on the reason + structured one-hots
+ lexicon domain scores. Input rows are plain dicts (DecisionLog.model_dump())."""
from __future__ import annotations

import re

import numpy as np
from scipy import sparse
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer

from . import framework, lexicon

TOKEN_RE = re.compile(r"[\wÄÖÜäöüß']+")


def tokens(text: str) -> list[str]:
    return TOKEN_RE.findall((text or "").lower())


def structured(row: dict) -> dict[str, float]:
    f: dict[str, float] = {
        f"decision={row['decision']}": 1.0,
        f"tool={row['ai_tool_type']}": 1.0,
        f"task={row['task_type']}": 1.0,
        f"time={row['decision_time_bucket']}": 1.0,
        "self_conf": row["self_confidence"] / 5.0,
        "edit_ratio": float(row.get("edit_ratio") or 0.0),
        "n_tokens": min(len(tokens(row.get("reason", ""))), 40) / 40.0,
    }
    acts = [a for a in row.get("verification_actions") or [] if a != "none"]
    for a in acts:
        f[f"verif={a}"] = 1.0
    if not acts:
        f["verif=none"] = 1.0
    scores = lexicon.domain_scores(lexicon.match(row.get("reason", "")))
    for d in framework.DOMAINS:
        f[f"lex_{d}"] = scores[d]
    return f


class FeatureBuilder(BaseEstimator, TransformerMixin):
    """sklearn transformer over a sequence of log dicts."""

    def __init__(self, struct_weight: float = 0.5, char_weight: float = 1.0):
        self.struct_weight = struct_weight
        self.char_weight = char_weight

    @staticmethod
    def _texts(X) -> list[str]:
        return [(r.get("reason") or "").lower() for r in X]

    def fit(self, X, y=None):
        X = list(X)
        texts = self._texts(X)
        self.word_ = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=1, token_pattern=r"(?u)\b\w\w+\b")
        self.char_ = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True, min_df=2)
        self.dict_ = DictVectorizer(sparse=True)
        self.word_.fit(texts)
        self.char_.fit(texts)
        self.dict_.fit([structured(r) for r in X])
        self.n_word_ = len(self.word_.vocabulary_)
        return self

    def transform(self, X):
        X = list(X)
        texts = self._texts(X)
        w = self.word_.transform(texts)
        c = self.char_.transform(texts) * self.char_weight
        s = self.dict_.transform([structured(r) for r in X]) * self.struct_weight
        return sparse.hstack([w, c, s]).tocsr()

    def word_feature_names(self) -> np.ndarray:
        return self.word_.get_feature_names_out()

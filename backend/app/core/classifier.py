"""Rules layer + calibrated multinomial logistic regression, ensembled per domain.

    p = normalise(alpha * p_LR + (1 - alpha) * p_rules)

The competence within the predicted domain comes from a 19-class LR head blended with
cue weights. All of it is deterministic and testable; no LLM is involved in the decision.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline

from . import framework, lexicon
from .features import FeatureBuilder

DOMAINS = list(framework.DOMAINS)
# Function words never shown as "evidence" even if the LR leans on them.
STOPWORDS = set("""a an and are as at be but by for from had has have i if in is it its me my no not of on or so that the
this to was we were with you your ok also aus auch auf bei bin das dass dem den der des die du ein eine einen er es
hat habe ich ihr im in ist ja mit mir nicht noch nur oder sie sieht so und von war wie wir zu gut good fine""".split())


def _make_pipeline(C: float) -> Pipeline:
    return Pipeline([("features", FeatureBuilder()), ("lr", LogisticRegression(C=C, max_iter=5000))])


@dataclass
class Prediction:
    p_lr: dict[str, float]
    p_lr_raw: dict[str, float]
    p_rules: dict[str, float]
    p: dict[str, float]
    hits: list[lexicon.CueHit]
    competence_scores: dict[str, float]


class CompetenceModel:
    """Trainable artifact persisted with joblib."""

    def __init__(self, C: float = 4.0, calibration: str = "sigmoid", cv: int = 5, alpha: float = 0.6):
        self.C = C
        self.calibration = calibration
        self.cv = cv
        self.alpha = alpha

    # ------------------------------------------------------------------ training
    def fit(self, rows: list[dict], domains: list[str], competences: list[str],
            groups: list[str] | None = None) -> "CompetenceModel":
        """`groups` (template ids) -> calibration folds never share a template, so the calibrator
        sees genuinely unseen phrasing instead of near-duplicates (less overconfidence)."""
        X = np.array(rows, dtype=object)
        y = np.array(domains)
        min_class = min(np.unique(y, return_counts=True)[1])
        method = self.calibration
        if method == "auto":
            method = "isotonic" if min_class >= 100 else "sigmoid"
        self.calibration_used_ = method
        if groups is not None:
            cv = list(GroupKFold(n_splits=self.cv).split(X, y, groups=np.array(groups)))
            self.calibration_folds_ = f"GroupKFold({self.cv}) by template"
        else:
            cv = min(self.cv, int(min_class))
            self.calibration_folds_ = f"StratifiedKFold({cv})"
        self.domain_model_ = CalibratedClassifierCV(_make_pipeline(self.C), method=method, cv=cv, ensemble=False)
        self.domain_model_.fit(X, y)
        self.raw_model_ = _make_pipeline(self.C).fit(X, y)  # uncalibrated twin: ECE 'before' + explanations
        self.comp_model_ = _make_pipeline(self.C).fit(X, np.array(competences))
        self.n_train_ = len(rows)
        return self

    # ------------------------------------------------------------------ inference
    @staticmethod
    def _as_dict(classes, probs) -> dict[str, float]:
        d = {c: 0.0 for c in DOMAINS}
        for c, p in zip(classes, probs):
            d[str(c)] = float(p)
        return d

    def predict(self, row: dict, alpha: float | None = None) -> Prediction:
        return self.predict_many([row], alpha=alpha)[0]

    def predict_many(self, rows: list[dict], alpha: float | None = None) -> list[Prediction]:
        if not rows:
            return []
        X = np.array(rows, dtype=object)
        P_lr = self.domain_model_.predict_proba(X)
        P_raw = self.raw_model_.predict_proba(X)
        P_comp = self.comp_model_.predict_proba(X)
        return [self._combine(rows[i], P_lr[i], P_raw[i], P_comp[i], alpha) for i in range(len(rows))]

    def _combine(self, row: dict, plr, praw, pcomp, alpha: float | None) -> Prediction:
        a = self.alpha if alpha is None else alpha
        p_lr = self._as_dict(self.domain_model_.classes_, plr)
        p_raw = self._as_dict(self.raw_model_.classes_, praw)
        hits = lexicon.match(row.get("reason", ""))
        p_rules = lexicon.rule_probs(hits)
        mix = {d: a * p_lr[d] + (1 - a) * p_rules[d] for d in DOMAINS}
        tot = sum(mix.values())
        p = {d: v / tot for d, v in mix.items()}
        # fix rounding so the four values sum to exactly 1 within float precision
        top = max(p, key=p.get)
        p[top] = 1.0 - sum(v for d, v in p.items() if d != top)
        comp_p = dict(zip(self.comp_model_.classes_, pcomp))
        cue_s = lexicon.competence_scores(hits)
        cue_tot = sum(cue_s.values()) or 1.0
        comp_scores = {c: 0.5 * float(comp_p.get(c, 0.0)) + 0.5 * cue_s.get(c, 0.0) / cue_tot
                       for c in framework.competence_ids()}
        return Prediction(p_lr, p_raw, p_rules, p, hits, comp_scores)

    def best_competence(self, pred: Prediction, domain: str) -> str:
        cands = {c: s for c, s in pred.competence_scores.items() if c.startswith(domain + "-")}
        return max(sorted(cands), key=lambda c: cands[c])

    def top_lr_terms(self, row: dict, domain: str, k: int = 3) -> list[tuple[str, int, int, float]]:
        """Word n-grams with the largest positive contribution to `domain` that literally
        occur in the reason. Returns (span, start, end, contribution)."""
        reason = row.get("reason") or ""
        if not reason:
            return []
        fb: FeatureBuilder = self.raw_model_.named_steps["features"]
        lr: LogisticRegression = self.raw_model_.named_steps["lr"]
        cls = list(lr.classes_).index(domain)
        vec = fb.word_.transform([reason.lower()])
        coef = lr.coef_[cls][: fb.n_word_]
        names = fb.word_feature_names()
        idx = vec.nonzero()[1]
        contrib = sorted(((float(vec[0, i] * coef[i]), names[i]) for i in idx), reverse=True)
        out = []
        for c, term in contrib:
            if c <= 0 or len(out) >= k:
                break
            if all(w in STOPWORDS or len(w) < 3 for w in term.split()):
                continue
            m = re.search(r"\b" + r"\s+".join(re.escape(t) for t in term.split()) + r"\b", reason, re.I)
            if m:
                out.append((reason[m.start():m.end()], m.start(), m.end(), round(c, 4)))
        return out

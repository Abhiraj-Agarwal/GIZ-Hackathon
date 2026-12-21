"""Runtime configuration: thresholds.yaml + environment. Re-read on demand so tests can
override values (the abstention boundary tests prove the config is actually wired)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .paths import REPO_ROOT, THRESHOLDS_FILE


@dataclass(frozen=True)
class Thresholds:
    version: str
    tau: float
    delta: float
    ambiguous_min_prob: float
    min_reason_tokens: int
    conflict_min_strength: float
    alpha: float
    band_high: float
    k_min_group: int
    blind_time_bucket: str
    blind_strong_conf: int
    generic_reasons: frozenset[str] = field(default_factory=frozenset)
    overconf_min_conf: int = 5


def load_thresholds(path: Path | None = None, **overrides) -> Thresholds:
    with open(path or THRESHOLDS_FILE, encoding="utf-8") as fh:
        y = yaml.safe_load(fh)
    k_env = setting("K_MIN_GROUP").strip()  # environment first, then .env (as .env.example documents)
    t = dict(
        version=str(y["version"]), tau=float(y["tau"]), delta=float(y["delta"]),
        ambiguous_min_prob=float(y["ambiguous_min_prob"]), min_reason_tokens=int(y["min_reason_tokens"]),
        conflict_min_strength=float(y["conflict_min_strength"]), alpha=float(y["alpha"]),
        band_high=float(y["confidence_bands"]["high"]),
        k_min_group=int(k_env) if k_env and k_env.isdigit() else int(y["k_min_group"]),
        blind_time_bucket=y["blind_acceptance"]["time_bucket"],
        blind_strong_conf=int(y["blind_acceptance"]["strong_if_confidence_at_least"]),
        generic_reasons=frozenset(s.strip().lower() for s in y["blind_acceptance"]["generic_reasons"]),
        overconf_min_conf=int(y["overconfident_reject"]["min_self_confidence"]),
    )
    t.update(overrides)
    return Thresholds(**t)


def _read_env_file() -> dict[str, str]:
    env: dict[str, str] = {}
    p = REPO_ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    return env


def setting(name: str, default: str = "") -> str:
    """Environment variable first, then .env, then default. Never logged."""
    if name in os.environ:
        return os.environ[name]
    return _read_env_file().get(name, default)

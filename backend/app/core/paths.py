"""Central file locations. Everything is resolved relative to the repo root."""
from __future__ import annotations

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent

DATA_DIR = BACKEND_DIR / "data"
FRAMEWORK_FILE = DATA_DIR / "framework" / "ailit_competences.json"
SYNTHETIC_FILE = DATA_DIR / "synthetic" / "decision_logs.jsonl"
GOLDEN_FILE = DATA_DIR / "golden" / "golden_fixtures.jsonl"
PII_ATTACK_FILE = DATA_DIR / "golden" / "pii_attack_fixtures.jsonl"
FIRST_NAMES_FILE = DATA_DIR / "pii" / "first_names.txt"
TIPS_FILE = DATA_DIR / "tips" / "tips.yaml"

MODELS_DIR = BACKEND_DIR / "models"
MODEL_FILE = MODELS_DIR / "classifier.joblib"
MODEL_CARD_FILE = MODELS_DIR / "model_card.json"

CONFIG_DIR = REPO_ROOT / "config"
THRESHOLDS_FILE = CONFIG_DIR / "thresholds.yaml"

REPORTS_DIR = REPO_ROOT / "reports" / "metrics"
FIGURES_DIR = REPO_ROOT / "docs" / "figures"
FRONTEND_DIST = REPO_ROOT / "frontend" / "dist"
VAR_DIR = BACKEND_DIR / "var"

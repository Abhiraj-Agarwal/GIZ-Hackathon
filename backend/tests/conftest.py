from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("LLM_PROVIDER", "none")

from app.core.paths import GOLDEN_FILE, PII_ATTACK_FILE, SYNTHETIC_FILE  # noqa: E402


def _jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


@pytest.fixture(scope="session")
def synthetic():
    return _jsonl(SYNTHETIC_FILE)


@pytest.fixture(scope="session")
def golden():
    return _jsonl(GOLDEN_FILE)


@pytest.fixture(scope="session")
def pii_fixtures():
    return _jsonl(PII_ATTACK_FILE)


@pytest.fixture()
def valid_log() -> dict:
    return {
        "log_id": "3f1e0c4e-8a3b-4d2e-9c1f-1234567890ab",
        "class_code": "7B-2027",
        "grade_band": "7-8",
        "subject": "Geschichte",
        "task_type": "research",
        "ai_tool_type": "chatbot",
        "ai_output_excerpt": "The Berlin Wall fell in 1991.",
        "decision": "reject",
        "reason": "I checked the textbook and the date was wrong, so I rejected it.",
        "self_confidence": 4,
        "decision_time_bucket": "1-5min",
        "edit_ratio": None,
        "verification_actions": ["checked_source"],
        "iso_week": "2026-W50",
        "lang": "en",
    }


# isolated, in-memory SQLite for every test session (never touches backend/var/)
os.environ["NAVIGATOR_DB"] = ":memory:"

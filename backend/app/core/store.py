"""In-memory store of (validated log, classification) pairs that the dashboard aggregates over.
Raw logs live only in process memory; nothing here is written to disk."""
from __future__ import annotations

import json
import threading
from typing import Optional

from . import pipeline
from .paths import SYNTHETIC_FILE
from .schema import ClassificationResult, DecisionLog


class Store:
    def __init__(self) -> None:
        self._pairs: list[tuple[dict, ClassificationResult]] = []
        self._lock = threading.Lock()
        self.loaded_from: Optional[str] = None

    def pairs(self) -> list[tuple[dict, ClassificationResult]]:
        with self._lock:
            return list(self._pairs)

    def add(self, out: pipeline.BatchOutput) -> int:
        by_id = {lg["log_id"]: lg for lg in out.logs}
        new = [(by_id[r.log_id], r) for r in out.results if r.log_id in by_id]
        with self._lock:
            known = {lg["log_id"] for lg, _ in self._pairs}
            new = [p for p in new if p[0]["log_id"] not in known]
            self._pairs.extend(new)
        return len(new)

    def reset(self) -> None:
        with self._lock:
            self._pairs.clear()

    def load_synthetic(self) -> pipeline.BatchOutput:
        with open(SYNTHETIC_FILE, encoding="utf-8") as fh:
            rows = [json.loads(x) for x in fh if x.strip()]
        records = [{k: r[k] for k in DecisionLog.model_fields} for r in rows]  # gold labels never enter the app
        out = pipeline.get_engine().classify_records(records, paraphrase=False)  # demo data: templates, no LLM calls
        self.reset()
        self.add(out)
        self.loaded_from = SYNTHETIC_FILE.name
        return out

    def __len__(self) -> int:
        return len(self._pairs)


STORE = Store()

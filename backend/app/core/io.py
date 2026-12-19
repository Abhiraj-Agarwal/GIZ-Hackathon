"""Parse uploaded batches (JSON array, JSONL or CSV) into raw record dicts."""
from __future__ import annotations

import csv
import io
import json

INT_FIELDS = {"self_confidence"}
FLOAT_FIELDS = {"edit_ratio"}
LIST_FIELDS = {"verification_actions"}


def _coerce_csv_row(row: dict) -> dict:
    out: dict = {}
    for k, v in row.items():
        if k is None:
            continue
        k = k.strip()
        v = (v or "").strip() if isinstance(v, str) else v
        if k in INT_FIELDS:
            out[k] = int(v) if str(v).lstrip("-").isdigit() else v
        elif k in FLOAT_FIELDS:
            try:
                out[k] = float(v) if v not in ("", None) else None
            except ValueError:
                out[k] = v
        elif k in LIST_FIELDS:
            if v.startswith("["):
                out[k] = json.loads(v)
            else:
                out[k] = [x.strip() for x in v.replace("|", ";").split(";") if x.strip()]
        else:
            out[k] = v
    return out


def parse(data: bytes, filename: str = "", content_type: str = "") -> list[dict]:
    text = data.decode("utf-8-sig")
    name = (filename or "").lower()
    stripped = text.lstrip()
    if name.endswith(".csv") or "csv" in content_type:
        return [_coerce_csv_row(r) for r in csv.DictReader(io.StringIO(text))]
    if stripped.startswith("["):
        val = json.loads(stripped)
        if not isinstance(val, list):
            raise ValueError("JSON body must be an array of logs")
        return val
    rows = []
    for i, line in enumerate(text.splitlines()):
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise ValueError(f"line {i + 1} is not valid JSON") from e
    return rows

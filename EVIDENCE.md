# EVIDENCE.md

Gate evidence: command + key output lines. Newest gate at the bottom.

## Gate 0 — scaffold (2026-12-19)
```
$ python tasks.py setup   (venv + requirements-dev.txt installed)
$ cd backend && python -c "import app.core.framework as f; assert len(f.load())==19"
framework OK: 19 competences
```

## Gate 1 — data & schema (2026-12-19)
```
$ python tasks.py data   (run twice)
wrote 240 logs -> backend/data/synthetic/decision_logs.jsonl  sha256=d08b92e741ab6632dacc3af7a5b428ab21cc02b440a16fb7fcf1749ecaff205d
wrote 240 logs -> backend/data/synthetic/decision_logs.jsonl  sha256=d08b92e741ab6632dacc3af7a5b428ab21cc02b440a16fb7fcf1749ecaff205d
$ python scripts/build_fixtures.py
golden: 50 logs; pii fixtures: 32 (22 PII, 10 look-alikes)
$ pytest tests/test_schema.py tests/test_pii.py tests/test_synthetic.py -q  (pipeline-dependent PII tests deferred to Phase 2)
60 passed, 2 deselected
PII recall on attack fixtures: 22/22 = 100 %, false positives on look-alikes: 0/10 = 0 %
Composition: 190 clear (>=28/domain, every competence >=3), 20 ambiguous, 15 blind acceptance,
5 overconfident reject, 5 empty reason, 5 off-topic; DE 51 % / EN 49 %; accept 47 % / change 25 % / reject 28 %.
```

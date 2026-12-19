import random

import pytest
from fastapi.testclient import TestClient
from sklearn.metrics import cohen_kappa_score

from app.core import validation


@pytest.mark.parametrize("seed", range(8))
def test_own_kappa_equals_sklearn(seed):
    rng = random.Random(seed)
    labels = ["ENG", "CRE", "MAN", "SHA", "unclear"]
    a = [rng.choice(labels) for _ in range(40)]
    b = [x if rng.random() < 0.6 else rng.choice(labels) for x in a]
    assert validation.cohen_kappa(a, b) == pytest.approx(cohen_kappa_score(a, b), abs=1e-12)


def test_kappa_edge_cases():
    assert validation.cohen_kappa(["ENG"] * 5, ["ENG"] * 5) == 1.0
    with pytest.raises(ValueError):
        validation.cohen_kappa([], [])


def test_recommendation_changes_when_kappa_below_threshold():
    from app.main import app
    with TestClient(app) as c:
        q = c.post("/api/validation/Q1-2027/sample", params={"n": 10}).json()["items"]
        for it in q:  # teacher disagrees with everything -> kappa < 0.6
            assert c.post(f"/api/validation/items/{it['item_id']}", json={"agree": False}).status_code == 200
        bad = c.get("/api/validation/Q1-2027/agreement").json()
        assert bad["n_labelled"] >= 10 and bad["kappa"] < 0.6 and bad["status"] == "below_threshold"
        assert "raise tau" in bad["recommendation"]["en"]
        q = c.post("/api/validation/5A-2027/sample", params={"n": 10}).json()["items"]
        for it in q:  # teacher agrees with everything -> kappa high
            c.post(f"/api/validation/items/{it['item_id']}", json={"agree": True})
        good = c.get("/api/validation/5A-2027/agreement").json()
        assert good["status"] == "ok" and good["recommendation"]["en"] != bad["recommendation"]["en"]
        # an item can only be labelled once
        assert c.post(f"/api/validation/items/{q[0]['item_id']}", json={"agree": True}).status_code == 404

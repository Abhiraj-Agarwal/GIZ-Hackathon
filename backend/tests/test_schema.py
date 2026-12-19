import pytest
from pydantic import ValidationError

from app.core.schema import DecisionLog


def test_valid_log_passes(valid_log):
    log = DecisionLog.model_validate(valid_log)
    assert log.class_code == "7B-2027"


@pytest.mark.parametrize("field", ["name", "pupil_id", "student_name", "email", "birth_date"])
def test_unknown_identity_field_rejected(valid_log, field):
    valid_log[field] = "x"
    with pytest.raises(ValidationError):
        DecisionLog.model_validate(valid_log)


@pytest.mark.parametrize("code", ["7b-2027", "Klasse 7B", "7B2027", "TOOLONG7-2027", "7B-27", "Lena-2027"])
def test_bad_class_code_rejected(valid_log, code):
    valid_log["class_code"] = code
    with pytest.raises(ValidationError):
        DecisionLog.model_validate(valid_log)


@pytest.mark.parametrize("decision", ["accept", "reject"])
def test_edit_ratio_only_for_change(valid_log, decision):
    valid_log["decision"] = decision
    valid_log["edit_ratio"] = 0.4
    with pytest.raises(ValidationError):
        DecisionLog.model_validate(valid_log)
    valid_log["decision"] = "change"
    assert DecisionLog.model_validate(valid_log).edit_ratio == 0.4


@pytest.mark.parametrize("week", ["2026-50", "2026-W60", "2026-W00", "26-W50", "2026-12-14", "2026-W5"])
def test_bad_iso_week_rejected(valid_log, week):
    valid_log["iso_week"] = week
    with pytest.raises(ValidationError):
        DecisionLog.model_validate(valid_log)


def test_field_limits(valid_log):
    valid_log["reason"] = "x" * 501
    with pytest.raises(ValidationError):
        DecisionLog.model_validate(valid_log)
    valid_log["reason"] = ""
    valid_log["self_confidence"] = 6
    with pytest.raises(ValidationError):
        DecisionLog.model_validate(valid_log)

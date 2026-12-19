from app.core import pipeline, transparency
from app.core.config import load_thresholds

BILINGUAL = ["method_summary", "training_data", "inputs_not_used", "human_oversight", "intended_use",
             "prohibited_uses", "known_limitations", "regulatory_notes"]
REQUIRED = ["label_version", "system_name", "is_automated", "method_summary", "model_version", "training_data",
            "inputs_used", "inputs_not_used", "output_status", "confidence_band", "human_oversight", "intended_use",
            "prohibited_uses", "known_limitations", "framework_ref", "regulatory_notes", "generated_at"]


def _label(valid_log):
    return pipeline.get_engine().classify_records([valid_log]).results[0].transparency_label


def test_label_has_all_fields_in_de_and_en(valid_log):
    lab = _label(valid_log).model_dump()
    for f in REQUIRED:
        assert f in lab and lab[f] not in (None, "", [], {}), f
    for f in BILINGUAL:
        assert set(lab[f]) == {"de", "en"} and all(lab[f][k] for k in ("de", "en")), f
    assert lab["is_automated"] is True
    md_de = transparency.to_markdown(_label(valid_log), "de")
    md_en = transparency.to_markdown(_label(valid_log), "en")
    assert "Transparenz-Karte" in md_de and "Transparency label" in md_en


def test_prohibited_uses_and_band_match(valid_log):
    res = pipeline.get_engine().classify_records([valid_log]).results[0]
    lab = res.transparency_label
    assert "individual grading" in lab.prohibited_uses["en"]
    assert "Einzelbewertung" in lab.prohibited_uses["de"]
    thr = load_thresholds()
    expected = "abstained" if res.status == "abstained" else ("high" if res.confidence >= thr.band_high else
                                                              "medium" if res.confidence >= thr.tau else "low")
    assert lab.confidence_band == expected
    assert "Art. 50" in " ".join(lab.regulatory_notes["en"])

"""Transparency label ("nutrition label") generator: JSON, Markdown and card data, DE + EN.
Regulatory references were verified on 2026-12-19 (see DECISIONS.md D0.7)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from . import framework
from .schema import TransparencyLabel

LABEL_VERSION = "tl-1.0"
SYSTEM_NAME = "KI-Kompetenz-Navigator / AI Competence Navigator"

LIMITATIONS = {
    "de": [
        "Trainiert ausschließlich auf synthetischen, maschinell erzeugten Protokollen; noch nicht mit echten Klassen erprobt.",
        "Die deutschen Texte wurden nicht von einer muttersprachlichen Lehrkraft geprüft.",
        "Eine Begründung erhält höchstens einen Haupt- und einen Nebenbereich; echte Begründungen sind oft vielschichtiger.",
        "Kurze, umgangssprachliche oder ungewöhnliche Formulierungen führen häufiger zu Enthaltungen oder Fehlern.",
        "Die Selbstsicherheit der Schüler:innen und die Modellsicherheit sind getrennte Größen und werden nie vermischt.",
    ],
    "en": [
        "Trained only on synthetic, machine-generated logs; not yet tested with real classes.",
        "The German texts have not been reviewed by a native-speaker teacher.",
        "Each reason gets at most one primary and one secondary domain; real reasoning is often richer.",
        "Short, slangy or unusual phrasing leads to more abstentions and errors.",
        "Pupil self-confidence and model confidence are separate quantities and are never merged.",
    ],
}
REGULATORY = {
    "de": [
        "EU-KI-Verordnung (VO (EU) 2024/1689) Art. 50: Kennzeichnung als automatisiertes System; diese Karte macht Methode, Daten und Grenzen offen.",
        "EU-KI-Verordnung Art. 4 (KI-Kompetenz): unterstützt Schulen bei der Förderung von KI-Kompetenz.",
        "EU-KI-Verordnung Anhang III Nr. 3 b (Bewertung von Lernergebnissen ist Hochrisiko): das System bewertet bewusst keine einzelnen Schüler:innen; vor einem Pilotbetrieb ist eine rechtliche Prüfung nötig.",
        "DSGVO Art. 5 Abs. 1 lit. c (Datenminimierung) und Art. 25 (Datenschutz durch Technikgestaltung): keine Kennungen, nur Klassenaggregate, k-Anonymität (k=5).",
        "DSGVO Art. 35: vor einem Pilotbetrieb ist eine Datenschutz-Folgenabschätzung vorgesehen.",
    ],
    "en": [
        "EU AI Act (Reg. (EU) 2024/1689) Art. 50: disclosed as an automated system; this card states method, data and limits.",
        "EU AI Act Art. 4 (AI literacy): supports schools in building AI literacy.",
        "EU AI Act Annex III point 3(b) (evaluating learning outcomes is high-risk): the system deliberately does not assess individual pupils; a legal assessment is required before any pilot.",
        "GDPR Art. 5(1)(c) (data minimisation) and Art. 25 (data protection by design): no identifiers, class aggregates only, k-anonymity (k=5).",
        "GDPR Art. 35: a data protection impact assessment is planned before any pilot.",
    ],
}


def make_label(*, model_version: str, data_hash: str, n_train: int, output_status: str, confidence_band: str,
               llm_paraphrase: bool, generated_at: Optional[str] = None, k_min_group: int = 5) -> TransparencyLabel:
    meta = framework.meta()
    llm_de = "ja (nur Umformulierung, geprüft)" if llm_paraphrase else "nein"
    llm_en = "yes (rephrasing only, validated)" if llm_paraphrase else "no"
    return TransparencyLabel(
        label_version=LABEL_VERSION,
        system_name=SYSTEM_NAME,
        is_automated=True,
        method_summary={
            "de": f"Regeln (DE/EN-Hinweiswörter) + kalibrierte logistische Regression; Enthaltung bei Unsicherheit. LLM-Umformulierung: {llm_de}.",
            "en": f"Rules (DE/EN cue lexicon) + calibrated logistic regression; abstains when uncertain. LLM paraphrase: {llm_en}.",
        },
        model_version=model_version,
        training_data={
            "de": f"synthetisch, {n_train} Protokolle, Daten-Hash {data_hash}",
            "en": f"synthetic, {n_train} logs, data hash {data_hash}",
        },
        inputs_used=["decision", "reason", "verification_actions", "decision_time_bucket", "self_confidence",
                     "ai_tool_type", "task_type", "edit_ratio"],
        inputs_not_used={
            "de": "keine Namen, keine Schüler-Kennungen, keine Noten, keine Zeitangaben feiner als die Kalenderwoche",
            "en": "no names, no pupil identifiers, no grades, no timestamps finer than ISO week",
        },
        output_status=output_status,
        confidence_band=confidence_band,  # type: ignore[arg-type]
        human_oversight={
            "de": "Bei niedriger Sicherheit und Enthaltungen ist eine Prüfung durch die Lehrkraft nötig; das Urteil der Lehrkraft hat immer Vorrang.",
            "en": "Teacher review required for low-confidence and abstained items; teacher judgement overrides the system.",
        },
        intended_use={"de": "nur Unterrichtsplanung auf Klassenebene", "en": "class-level lesson planning only"},
        prohibited_uses={
            "de": "Benotung, Ranking, Bewertung oder Entscheidungen über einzelne Schüler:innen (keine Einzelbewertung)",
            "en": "grading, ranking, assessing or making decisions about individual pupils (no individual grading)",
        },
        known_limitations=LIMITATIONS,
        framework_ref={"name": meta["framework"], "url": meta["source_url"], "accessed": meta["accessed"],
                       "k_min_group": str(k_min_group)},
        regulatory_notes=REGULATORY,
        generated_at=generated_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    )


def to_markdown(label: TransparencyLabel, lang: str = "en") -> str:
    L = lang
    t = {"de": ("Transparenz-Karte", "Automatisiertes System", "Methode", "Modellversion", "Trainingsdaten",
                "Verwendete Eingaben", "Nicht verwendet", "Status", "Sicherheitsband", "Menschliche Aufsicht",
                "Zweck", "Verboten", "Bekannte Grenzen", "Rahmenwerk", "Rechtliche Hinweise", "Erstellt"),
         "en": ("Transparency label", "Automated system", "Method", "Model version", "Training data", "Inputs used",
                "Inputs not used", "Status", "Confidence band", "Human oversight", "Intended use", "Prohibited uses",
                "Known limitations", "Framework", "Regulatory notes", "Generated")}[L]
    lines = [f"# {t[0]} — {label.system_name}", "",
             f"- **{t[1]}:** {'ja' if L == 'de' else 'yes'}",
             f"- **{t[2]}:** {label.method_summary[L]}",
             f"- **{t[3]}:** `{label.model_version}`",
             f"- **{t[4]}:** {label.training_data[L]}",
             f"- **{t[5]}:** {', '.join(label.inputs_used)}",
             f"- **{t[6]}:** {label.inputs_not_used[L]}",
             f"- **{t[7]}:** {label.output_status}",
             f"- **{t[8]}:** {label.confidence_band}",
             f"- **{t[9]}:** {label.human_oversight[L]}",
             f"- **{t[10]}:** {label.intended_use[L]}",
             f"- **{t[11]}:** {label.prohibited_uses[L]}",
             f"- **{t[13]}:** {label.framework_ref['name']} ({label.framework_ref['url']})", "",
             f"## {t[12]}", *[f"- {x}" for x in label.known_limitations[L]], "",
             f"## {t[14]}", *[f"- {x}" for x in label.regulatory_notes[L]], "",
             f"_{t[15]}: {label.generated_at} · {label.label_version}_"]
    return "\n".join(lines) + "\n"

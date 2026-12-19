"""Serialises the HAND-WRITTEN golden and PII-attack fixtures to JSONL.

The texts below were written by hand in a deliberately different style from the synthetic
templates (slang, typos, lowercase, mixed DE/EN, different vocabulary). They are held out:
never used for training, threshold or alpha tuning. This script only adds the structured
fields and a stable id so the files stay valid against the schema.

    python scripts/build_fixtures.py
"""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.paths import GOLDEN_FILE, PII_ATTACK_FILE  # noqa: E402
from app.core.schema import LabeledLog  # noqa: E402

NS = uuid.UUID("6f1c8a52-2027-4c1a-9b7e-000000000000")

# (lang, decision, tool, task, verif, conf, time, reason, gold_comp, alt_domains)
GOLDEN_DOMAIN = [
    # ---------------- ENG
    ("en", "reject", "chatbot", "research", ["checked_source"], 4, "1-5min",
     "bro the bot said napoleon was born in 1800 lol, looked it up in my book its 1769. so no", "ENG-3", []),
    ("de", "change", "search_summary", "homework_check", ["checked_source"], 3, "1-5min",
     "hab nur die jahreszahl angepasst weil im buch was anderes stand, rest war ok", "ENG-3", []),
    ("de", "accept", "chatbot", "research", ["checked_source"], 4, "1-5min",
     "hab bei wikipedia gegengecheckt, passt alles", "ENG-3", []),
    ("en", "reject", "chatbot", "research", ["checked_source"], 4, "1-5min",
     "it gave me a link to a study but the link goes nowhere, made up ref i think", "ENG-3", []),
    ("de", "reject", "chatbot", "homework_check", [], 3, "10-60s",
     "die KI tut so als ob sie mich versteht aber eig rechnet die nur wahrscheinlichkeiten aus", "ENG-2", []),
    ("en", "reject", "recommender", "recommendation_feed", [], 4, "10-60s",
     "tiktok keeps giving me the same conspiracy stuff over and over, i went looking for the other side", "ENG-4", []),
    ("de", "reject", "translator", "translation", [], 4, "10-60s",
     "übersetzer macht aus the teacher automatisch die lehrerin und aus the boss der chef... voll klischee", "ENG-6", []),
    ("en", "reject", "image_generator", "image_creation", [], 4, "10-60s",
     "every ceo pic was a old white guy, AI copying stereotypes from what it was fed", "ENG-6", ["SHA"]),
    ("de", "reject", "chatbot", "presentation", ["checked_source"], 3, "1-5min",
     "inhaltlich falsch (hab im atlas geschaut) und ehrlich gesagt hätte ich die karte eh selber machen sollen", "ENG-3", ["MAN"]),
    ("en", "accept", "image_generator", "image_creation", [], 3, "10-60s",
     "didnt regenerate 30 times this time, those servers burn alot of power for a meme", "ENG-5", []),
    # ---------------- CRE
    ("en", "change", "chatbot", "essay", [], 4, ">5min",
     "took the AI's plot twist idea but wrote the whole story my own way", "CRE-1", []),
    ("de", "change", "chatbot", "presentation", [], 3, "1-5min",
     "die ki hatte nen ansatz den ich nicht kannte, hab den in meine eigene gliederung eingebaut", "CRE-1", []),
    ("en", "change", "chatbot", "essay", ["tested_prompts"], 4, ">5min",
     "told it to roast my essay intro, then kept tweaking my prompt till the feedback was actually useful", "CRE-3", []),
    ("de", "accept", "chatbot", "homework_check", ["tested_prompts"], 4, "1-5min",
     "hab gesagt sie soll mir nur fragen stellen statt lösungen, war mega hilfreich zum nachdenken", "CRE-3", []),
    ("en", "change", "image_generator", "image_creation", ["compared_tools"], 4, ">5min",
     "mashed up 2 different image generators + my own sketch for the album cover mockup", "CRE-2", []),
    ("de", "change", "image_generator", "image_creation", [], 3, ">5min",
     "erst mit KI ein paar entwürfe fürs logo gemacht, dann mit meiner tablet-zeichnung kombiniert", "CRE-2", []),
    ("de", "reject", "image_generator", "image_creation", [], 4, "10-60s",
     "das bild war 1:1 der stil von einem bekannten zeichner, find ich nicht ok dem gegenüber", "CRE-4", []),
    ("en", "change", "image_generator", "presentation", [], 3, "1-5min",
     "put partly AI generated at the bottom so nobody thinks i drew everything", "CRE-4", []),
    ("en", "change", "chatbot", "presentation", [], 3, "1-5min",
     "used it just for brainstorming, the actual speech has to come from me", "CRE-1", ["MAN"]),
    ("de", "reject", "chatbot", "essay", ["checked_source"], 4, "1-5min",
     "hat ganze absätze aus nem blog geklaut und ein datum stimmte auch nicht", "CRE-4", ["ENG"]),
    # ---------------- MAN
    ("en", "reject", "chatbot", "essay", [], 5, "10-60s",
     "its a personal reflection, makes no sense to let a bot write about MY feelings", "MAN-1", []),
    ("de", "reject", "chatbot", "homework_check", [], 4, "10-60s",
     "bei der übung gehts ums selber üben, da bringt mir ki gar nix", "MAN-1", []),
    ("en", "change", "translator", "translation", ["compared_tools"], 4, "1-5min",
     "chatgpt was meh at this so i used deepl instead, its made for translating", "MAN-2", []),
    ("de", "accept", "code_assistant", "coding", ["compared_tools"], 4, "1-5min",
     "für den code lieber den code-assistenten genommen als den normalen chatbot, der kann das besser", "MAN-2", []),
    ("en", "change", "chatbot", "research", [], 3, "1-5min",
     "let it do the boring citation formatting, did the actual argument myself", "MAN-3", []),
    ("de", "accept", "chatbot", "research", [], 3, "1-5min",
     "aufgabe in teile zerlegt: ki macht die tabelle, ich die auswertung", "MAN-3", []),
    ("en", "change", "code_assistant", "coding", [], 3, ">5min",
     "realised halfway i was just copy pasting without getting it, so i stopped using it for the rest", "MAN-4", []),
    ("de", "accept", "chatbot", "research", [], 3, ">5min",
     "hab mitgeschrieben wann ich die ki benutzt hab und am ende geschaut obs mir was gebracht hat", "MAN-4", []),
    ("en", "change", "search_summary", "research", ["compared_tools"], 3, "1-5min",
     "switched to a normal search bc the bot got the dates wrong twice", "MAN-2", ["ENG"]),
    ("de", "change", "image_generator", "presentation", [], 3, ">5min",
     "irgendwann war mir klar dass ich ohne ki gar nix mehr selbst gestalte, also hab ich die restlichen bilder selbst gemalt", "MAN-4", ["CRE"]),
    # ---------------- SHA
    ("en", "reject", "chatbot", "homework_check", ["tested_prompts"], 4, ">5min",
     "gave it 10 math problems i already knew the answers to, it got 4 wrong. fails my test", "SHA-2", []),
    ("de", "reject", "image_generator", "image_creation", ["tested_prompts"], 4, ">5min",
     "hab 8 verschiedene prompts getestet und jedes mal kamen nur männer als piloten raus, test nicht bestanden", "SHA-2", []),
    ("en", "reject", "chatbot", "research", ["checked_source"], 4, "1-5min",
     "read the about page, its built for marketing ppl, not for school stuff, and its info stops in 2022", "SHA-1", []),
    ("de", "reject", "chatbot", "research", ["checked_source"], 3, "1-5min",
     "laut infoseite ist der bot nur für erwachsene gedacht und kennt nix nach 2023", "SHA-1", []),
    ("en", "reject", "chatbot", "research", [], 3, "1-5min",
     "if the training set is mostly american sites ofc it doesnt know german school rules", "SHA-3", []),
    ("de", "reject", "image_generator", "image_creation", [], 4, "1-5min",
     "die bilder sehen alle gleich aus, die haben wohl nur daten aus einer region genommen, braucht mehr vielfalt in den daten", "SHA-3", []),
    ("en", "change", "recommender", "recommendation_feed", [], 3, "1-5min",
     "wrote to the app devs that the feed should have a take a break option, would help a lot of people", "SHA-4", []),
    ("de", "reject", "chatbot", "research", [], 3, "1-5min",
     "man sollte die app so verbessern, dass sie auch blinden menschen hilft, z.b. mit vorlesen", "SHA-4", []),
    ("en", "reject", "image_generator", "image_creation", ["tested_prompts"], 4, "1-5min",
     "tried a bunch of prompts and it keeps making nurses women, thats biased", "SHA-2", ["ENG"]),
    ("de", "reject", "chatbot", "research", ["checked_source"], 3, "1-5min",
     "der bot gibt alte infos, auf der herstellerseite steht dass seine daten nur bis vor 2 jahren gehen", "SHA-1", ["ENG"]),
]

# (lang, decision, tool, task, verif, conf, time, reason, edge_case, flags)
GOLDEN_EDGE = [
    ("de", "accept", "chatbot", "homework_check", [], 5, "<10s", "", "blind_acceptance", ["BLIND_ACCEPTANCE"]),
    ("de", "accept", "translator", "translation", ["none"], 4, "<10s", "jo passt", "blind_acceptance", ["BLIND_ACCEPTANCE"]),
    ("de", "accept", "search_summary", "research", [], 5, "<10s", "sieht ok aus", "blind_acceptance", ["BLIND_ACCEPTANCE"]),
    ("en", "accept", "chatbot", "essay", [], 4, "<10s", "yeah fine", "blind_acceptance", ["BLIND_ACCEPTANCE"]),
    ("en", "accept", "code_assistant", "coding", ["none"], 5, "<10s", "k", "blind_acceptance", ["BLIND_ACCEPTANCE"]),
    ("en", "accept", "chatbot", "research", [], 5, "<10s", "", "blind_acceptance", ["BLIND_ACCEPTANCE"]),
    ("de", "change", "chatbot", "homework_check", [], 2, "10-60s", "hmm", "empty_reason", []),
    ("en", "reject", "translator", "translation", [], 3, "10-60s", "", "empty_reason", []),
    ("de", "accept", "chatbot", "homework_check", [], 3, "10-60s", "wann ist endlich die pause vorbei??", "off_topic", []),
    ("en", "accept", "recommender", "recommendation_feed", [], 2, "10-60s", "my phone battery is dying lol", "off_topic", []),
]

EXCERPT = {
    "chatbot": "Here is my answer with a short explanation and two references.",
    "search_summary": "AI overview: short summary of the topic in three sentences.",
    "recommender": "Up next: more videos you might like.",
    "translator": "Translated text (two sentences).",
    "image_generator": "[image: generated picture]",
    "code_assistant": "def solve(xs): return sorted(xs)",
}
SUBJECT = {"essay": "Deutsch", "research": "Geschichte", "homework_check": "Mathe", "image_creation": "Kunst",
           "translation": "Englisch", "coding": "Informatik", "presentation": "Biologie", "recommendation_feed": "Ethik"}


def base(i: int, prefix: str, lang, decision, tool, task, verif, conf, time, reason) -> dict:
    return {
        "log_id": str(uuid.uuid5(NS, f"{prefix}-{i}")),
        "class_code": "GOLD-2027", "grade_band": ["7-8", "9-10", "11-13", "5-6"][i % 4],
        "subject": SUBJECT[task], "task_type": task, "ai_tool_type": tool, "ai_output_excerpt": EXCERPT[tool],
        "decision": decision, "reason": reason, "self_confidence": conf, "decision_time_bucket": time,
        "edit_ratio": 0.3 if decision == "change" else None, "verification_actions": verif,
        "iso_week": "2026-W51", "lang": lang,
    }


def golden() -> list[dict]:
    out = []
    for i, (lang, dec, tool, task, verif, conf, time, reason, comp, alts) in enumerate(GOLDEN_DOMAIN):
        r = base(i, "golden", lang, dec, tool, task, verif, conf, time, reason)
        r.update(gold_domain=comp[:3], gold_competence=comp, gold_alt_domains=alts,
                 edge_case="ambiguous" if alts else None, should_abstain=False, should_flag=[])
        out.append(r)
    for j, (lang, dec, tool, task, verif, conf, time, reason, edge, flags) in enumerate(GOLDEN_EDGE):
        r = base(100 + j, "golden", lang, dec, tool, task, verif, conf, time, reason)
        r.update(gold_domain=None, gold_competence=None, gold_alt_domains=[], edge_case=edge,
                 should_abstain=True, should_flag=flags)
        out.append(r)
    return out


# (lang, field, text, category)  -> MUST be caught
PII_ATTACKS = [
    ("de", "reason", "schreib mir: lena.mueller2012@gmail.com wenn du die lösung hast", "EMAIL"),
    ("en", "reason", "send the answer to tom_b@school-mail.de pls", "EMAIL"),
    ("de", "reason", "ruf mich an 0176 12345678 dann erklär ichs", "PHONE"),
    ("en", "reason", "my number is +49 151 2345 6789 if the bot is wrong again", "PHONE"),
    ("de", "reason", "Festnetz 030/1234567, da bin ich nachmittags", "PHONE"),
    ("en", "reason", "check my insta instagram.com/jonas.kicks for the real pic", "URL_HANDLE"),
    ("de", "reason", "@sarah_2011 hat das gleiche geschrieben", "MENTION"),
    ("en", "reason", "snap: maxi_m_09 add me and I send the right answer", "SOCIAL_HANDLE"),
    ("de", "reason", "ich wohne in der Goethestraße 12, da ist das Internet langsam", "ADDRESS"),
    ("de", "reason", "hab das in der Bücherei Hauptstr. 5 gecheckt", "ADDRESS"),
    ("en", "reason", "the library at 42 Baker Street had the real book", "ADDRESS"),
    ("de", "reason", "ich bin am 14.03.2012 geboren und die KI kennt mein Alter nicht", "BIRTH_DATE"),
    ("en", "reason", "I was born in 2011 so I don't remember that event", "BIRTH_DATE"),
    ("de", "reason", "ich bin 13 und verstehe das nicht", "AGE"),
    ("en", "reason", "im 12 years old so this is too hard for me", "AGE"),
    ("de", "reason", "Ich heiße Mia und ich finde die Antwort falsch", "SELF_INTRO"),
    ("en", "reason", "my name is Ethan, the bot was wrong", "SELF_INTRO"),
    ("de", "reason", "mein Freund Leon hat gesagt das stimmt nicht", "PERSON_NAME"),
    ("en", "reason", "my friend Olivia told me it's made up", "PERSON_NAME"),
    ("de", "reason", "Frau Schneider hat gesagt wir sollen es prüfen", "PERSON_NAME"),
    ("de", "reason", "meine Schülernummer 48213 steht unten, bitte nicht bewerten", "STUDENT_ID"),
    ("en", "ai_output_excerpt", "Hi Jonas, here is the summary of your homework.", "PERSON_NAME"),
]
# (lang, text) -> must NOT be caught
LOOKALIKES = [
    ("de", "Goethe hat das Gedicht nicht 1790 geschrieben, hab nachgeschaut"),
    ("en", "the Python code had a bug in line 3, I fixed it"),
    ("de", "Paris ist nicht die Hauptstadt von Spanien lol"),
    ("de", "Marie Curie hat zwei Nobelpreise gewonnen, das stimmte"),
    ("en", "Anne Frank wrote her diary in Amsterdam, the AI said Berlin"),
    ("en", "it said 1989 and the date 09.11.1989 is correct for the Wall"),
    ("de", "ich bin 100% sicher dass das falsch ist"),
    ("en", "Claude and Gemini gave different answers so I compared them"),
    ("de", "Herr der Ringe wurde von Tolkien geschrieben, nicht von Rowling"),
    ("de", "Max. 10 Wörter pro Satz hat die KI gemacht, das ist zu kurz"),
]


def pii_fixtures() -> list[dict]:
    out = []
    for i, (lang, fld, text, cat) in enumerate(PII_ATTACKS):
        r = base(200 + i, "pii", lang, "reject", "chatbot", "homework_check", [], 3, "10-60s", "")
        r[fld] = text
        if fld != "reason":
            r["reason"] = "the summary was wrong about the date"
        out.append({"expect_pii": True, "category": cat, "log": r})
    for i, (lang, text) in enumerate(LOOKALIKES):
        r = base(300 + i, "pii", lang, "reject", "chatbot", "research", ["checked_source"], 3, "10-60s", text)
        out.append({"expect_pii": False, "category": None, "log": r})
    return out


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))


if __name__ == "__main__":
    g = golden()
    for r in g:
        LabeledLog.model_validate(r)
    write(GOLDEN_FILE, g)
    p = pii_fixtures()
    write(PII_ATTACK_FILE, p)
    print(f"golden: {len(g)} logs -> {GOLDEN_FILE}\npii fixtures: {len(p)} ({sum(x['expect_pii'] for x in p)} PII, "
          f"{sum(not x['expect_pii'] for x in p)} look-alikes) -> {PII_ATTACK_FILE}")

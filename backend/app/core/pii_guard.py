"""PII guard: detects identity information in free-text fields and rejects the whole log.

Design: high recall on the patterns a pupil might realistically type (DE + EN), with name
detection restricted to *capitalised* names from a list *in a name context* to keep false
positives (Goethe, Python, Paris, ...) at zero. The raw text is never returned, stored or logged;
only category names leave this module.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

from .paths import FIRST_NAMES_FILE

REDACTION_TOKEN = "[ENTFERNT]"
SCANNED_FIELDS = ("reason", "ai_output_excerpt")

# Words in the name list that are also ordinary words, AI products or maths terms.
_EXCLUDED_NAMES = {"Mark", "Will", "Rose", "Hope", "Grace", "Faith", "Joy", "May", "June", "April",
                   "Summer", "Claude", "Alexa", "Siri", "Taylor", "Can", "Gemini", "Kim"}
# Famous surnames: "Marie Curie", "Anne Frank" are historical figures, not pupils.
_FAMOUS_SURNAMES = {"Curie", "Frank", "Einstein", "Luther", "Merkel", "Lovelace", "Kahlo", "Turing", "Newton",
                    "Darwin", "Mozart", "Beethoven", "Goethe", "Schiller", "King", "Jobs", "Gates", "Musk",
                    "Zuckerberg", "Hopper", "Kant", "Marx", "Bach", "Picasso", "Monet", "Gogh", "Vinci", "Dürer",
                    "Brandt", "Adenauer", "Scholl", "Kennedy", "Lincoln", "Washington", "Shelley", "Austen",
                    "Dickens", "Bonaparte", "Antoinette", "Humboldt", "Mandela", "Obama", "Röntgen"}

_CTX_BEFORE = {
    "freund", "freundin", "kumpel", "bruder", "schwester", "mitschüler", "mitschülerin", "banknachbar",
    "banknachbarin", "cousin", "cousine", "mama", "papa", "mutter", "vater", "mit", "von", "und", "ich",
    "heißt", "heisst", "namens", "friend", "buddy", "brother", "sister", "classmate", "mom", "mum", "dad",
    "with", "and", "by", "called", "named", "lehrer", "lehrerin", "teacher", "tutor", "partner", "partnerin",
    "neighbour", "neighbor", "nachbar", "nachbarin", "bff", "hi", "hallo", "hey", "hello", "liebe", "lieber",
    "dear", "servus", "moin",
}
_CTX_AFTER = {"hat", "hatte", "sagt", "sagte", "meint", "meinte", "findet", "fand", "said", "says", "told",
              "thinks", "thought", "und", "and", "aus", "from", "hilft", "half", "helped", "helps", "wohnt", "lives"}

_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_URL_HANDLE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:instagram|tiktok|facebook|twitter|x|snapchat|youtube|github|linkedin|twitch|discord)"
    r"\.(?:com|gg|tv)/@?[\w.\-]{2,}", re.I)
_SOCIAL_LABEL = re.compile(r"\b(?:insta|instagram|snap|snapchat|tiktok|discord)\s*[:=]\s*@?[\w.\-]{2,}", re.I)
_MENTION = re.compile(r"(?<![\w.@])@[A-Za-z0-9_.]{2,}")
_PHONE = re.compile(r"(?<!\w)(?:\+|00)\d{1,3}[\s\-/]?\(?\d{1,5}\)?(?:[\s\-/]?\d{2,}){2,}|(?<![\w.])0\d{2,5}[\s\-/]?\d{3,}(?:[\s\-/]?\d{2,})*")
_STREET = re.compile(
    r"\b[A-ZÄÖÜ][a-zäöüß\-]+(?:straße|strasse|str\.|weg|allee|gasse|platz|ring|damm|ufer)\s*\d{1,4}\s?[a-z]?\b"
    r"|\b[A-ZÄÖÜ][a-zäöüß]+\s(?:Straße|Strasse|Str\.|Weg|Allee|Gasse|Platz)\s*\d{1,4}\b"
    r"|\b\d{1,5}\s+[A-Z][a-z]+(?:\s[A-Z][a-z]+)?\s(?:Street|St\.|Road|Rd\.|Avenue|Ave\.|Lane|Drive|Close)\b")
_BIRTH_DATE = re.compile(
    r"\b\d{1,2}\.\s?\d{1,2}\.\s?(?:200[5-9]|201\d|202[0-2])\b"            # dd.mm.yyyy with a pupil-age year
    r"|\b(?:200[5-9]|201\d|202[0-2])-\d{2}-\d{2}\b"
    r"|\b(?:ich\s+(?:bin|wurde)\s+(?:am|im|in)?\s*[\w.\s]{0,20}geboren)"
    r"|\bgeboren\s+(?:am|im|in)\s+[\w.\s]{0,15}(?:200[5-9]|201\d|202[0-2])\b"
    r"|\b(?:i\s+was\s+born|i'?m\s+born|born\s+(?:in|on)\s+[\w\s,.]{0,15}(?:200[5-9]|201\d|202[0-2]))"
    r"|\b(?:mein\s+geburtstag|my\s+birthday|my\s+bday)\b", re.I)
_SELF_AGE = re.compile(
    r"\b(?:ich\s+bin|i\s+am|i'm|im|bin)\s+(?:erst\s+|schon\s+|only\s+|just\s+)?(?:[5-9]|1\d|20)(?!\s*%|\d|\s*(?:von|of|/|prozent|percent|mal|times))\b"
    r"|\b(?:[5-9]|1\d)\s*(?:jahre\s+alt|jahre|j\.\s*alt|years?\s+old|yo|y/o)\b", re.I)
_SELF_INTRO = re.compile(
    r"\b(?:ich\s+hei(?:ß|ss)e|mein\s+(?:vor|nach)?name\s+ist|my\s+(?:first\s+|last\s+|full\s+)?name\s+is|"
    r"i\s+am\s+called|i'?m\s+called|call\s+me|nennt\s+mich|man\s+nennt\s+mich)\b", re.I)
_HONORIFIC = re.compile(r"\b(?:Herr|Frau|Hr\.|Fr\.|Mr\.?|Mrs\.?|Ms\.?|Miss)\s+[A-ZÄÖÜ][a-zäöüß]{2,}")
_STUDENT_ID = re.compile(r"\b(?:schüler(?:in)?|student|pupil|matrikel)[\s\-]?(?:nr|nummer|id|number|no)\.?\s*[:#]?\s*\d{3,}", re.I)

_PATTERNS: tuple[tuple[str, re.Pattern], ...] = (
    ("EMAIL", _EMAIL),
    ("URL_HANDLE", _URL_HANDLE),
    ("SOCIAL_HANDLE", _SOCIAL_LABEL),
    ("MENTION", _MENTION),
    ("PHONE", _PHONE),
    ("ADDRESS", _STREET),
    ("BIRTH_DATE", _BIRTH_DATE),
    ("AGE", _SELF_AGE),
    ("SELF_INTRO", _SELF_INTRO),
    ("PERSON_NAME", _HONORIFIC),
    ("STUDENT_ID", _STUDENT_ID),
)

_TOKEN = re.compile(r"[A-Za-zÄÖÜäöüß][\wÄÖÜäöüß'\-]*")


@lru_cache(maxsize=1)
def first_names() -> frozenset[str]:
    names: set[str] = set()
    with open(FIRST_NAMES_FILE, encoding="utf-8") as fh:
        for line in fh:
            if line.lstrip().startswith("#"):
                continue
            names.update(w for w in line.split() if w)
    return frozenset(names - _EXCLUDED_NAMES)


@dataclass
class PIIResult:
    detected: bool
    categories: list[str] = field(default_factory=list)
    fields: list[str] = field(default_factory=list)


def _find_names(text: str) -> list[tuple[int, int]]:
    names = first_names()
    tokens = [(m.group(0), m.start(), m.end()) for m in _TOKEN.finditer(text)]
    hits: list[tuple[int, int]] = []
    for i, (tok, s, e) in enumerate(tokens):
        if tok not in names:
            continue
        nxt = tokens[i + 1][0] if i + 1 < len(tokens) else ""
        if nxt in _FAMOUS_SURNAMES:
            continue
        before = {t.lower() for t, _, _ in tokens[max(0, i - 3):i]}
        after = nxt.lower()
        possessive = text[e:e + 2] == "'s"  # "Lena's idea"
        if before & _CTX_BEFORE or after in _CTX_AFTER or possessive:
            hits.append((s, e))
        elif text[e:e + 1] == "," and i + 1 < len(tokens) and tokens[i + 1][0].lower() in {"meine", "mein", "my"}:
            hits.append((s, e))
    return hits


def find_spans(text: str) -> list[tuple[str, int, int]]:
    """Return (category, start, end) for every PII match in `text`."""
    if not text:
        return []
    spans: list[tuple[str, int, int]] = []
    for cat, pat in _PATTERNS:
        for m in pat.finditer(text):
            if cat == "PHONE" and sum(ch.isdigit() for ch in m.group(0)) < 7:
                continue
            spans.append((cat, m.start(), m.end()))
    spans.extend(("PERSON_NAME", s, e) for s, e in _find_names(text))
    return sorted(spans, key=lambda x: (x[1], x[2]))


def scan_text(text: str) -> list[str]:
    return sorted({c for c, _, _ in find_spans(text)})


def redact(text: str) -> str:
    """Replace every PII span with the redaction token (used for safe display in tests/tools)."""
    spans = find_spans(text)
    if not spans:
        return text
    out, pos = [], 0
    for _, s, e in spans:
        if s < pos:
            continue
        out.append(text[pos:s])
        out.append(REDACTION_TOKEN)
        pos = e
    out.append(text[pos:])
    return "".join(out)


def scan_record(record: dict) -> PIIResult:
    """Scan the free-text fields of a raw (not yet validated) log record."""
    cats: set[str] = set()
    fields: list[str] = []
    for f in SCANNED_FIELDS:
        val = record.get(f)
        if isinstance(val, str) and val:
            found = scan_text(val)
            if found:
                cats.update(found)
                fields.append(f)
    return PIIResult(detected=bool(cats), categories=sorted(cats), fields=fields)


def sanitize_record(record: dict) -> dict:
    """Copy of the record with every scanned free-text field replaced by the redaction token.
    The original text is not kept anywhere."""
    clean = dict(record)
    for f in SCANNED_FIELDS:
        if isinstance(clean.get(f), str) and clean[f]:
            clean[f] = REDACTION_TOKEN
    return clean

"""DE/EN cue lexicon -> AILit competence. Every match yields an evidence span with offsets.

Cues are written from the framework's competence statements and typical classroom phrasing.
They were frozen before the first golden-set evaluation (see DECISIONS.md D1.4).
Each cue: (id, competence_id, weight, regex). Matching is case-insensitive.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from . import framework

_B = r"\b"

# fmt: off
CUES_RAW: list[tuple[str, str, float, str]] = [
    # ------------------------------------------------------------------ ENG-1 AI in context
    ("eng1_ai_made_en", "ENG-1", 0.9, r"\b(written|made|generated|picked|chosen) by (an? |the )?(ai|algorithm)\b"),
    ("eng1_is_ai_en", "ENG-1", 0.8, r"\b(is|was|uses?|using) (also |actually )?(an? )?ai\b"),
    ("eng1_hidden_en", "ENG-1", 0.8, r"\b(behind the scenes|in the background|without (me )?noticing|ai is everywhere|lots of places)\b"),
    ("eng1_ai_made_de", "ENG-1", 0.9, r"\b(von|durch) (einer |der )?(ki|algorithmus)\b"),
    ("eng1_is_ai_de", "ENG-1", 0.8, r"\b(auch|ist|sei) (eine )?ki\b"),
    ("eng1_hidden_de", "ENG-1", 0.8, r"\b(im hintergrund|ki steckt|alltagsdinge\w*|überall ki|in vielen (alltags)?dingen)\b"),
    ("eng1_real_site", "ENG-1", 0.6, r"\b(nicht von einer echten|not a real (website|person|site))\b"),
    # ------------------------------------------------------------------ ENG-2 how AI works
    ("eng2_predict_en", "ENG-2", 1.0, r"\b(predicts?|predicting|guess(es|ing)?|calculat\w+) (the )?(likely|next|probable|probabilit)\w*"),
    ("eng2_nofeel_en", "ENG-2", 1.0, r"\b(no|has no|doesn'?t have|without) (real )?(feelings|emotions|understanding|consciousness|mind)\b"),
    ("eng2_noknow_en", "ENG-2", 1.0, r"\b(doesn'?t|does not|can'?t|cannot|isn'?t) (actually |really )?(know|understand|think|thinking)\b"),
    ("eng2_model_en", "ENG-2", 0.8, r"\b(statistical|language|probability) model\b|\bpatterns? (from|in) (its )?(training )?(data|text)\b"),
    ("eng2_person_en", "ENG-2", 0.7, r"\blike a (person|human)\b|\banthropomorph\w*"),
    ("eng2_prob_de", "ENG-2", 1.0, r"\bwahrscheinlich(e|en|keit)\b"),
    ("eng2_nofeel_de", "ENG-2", 1.0, r"\b(keine|hat keine|ohne) (echten )?(gefühle|bewusstsein|emotionen)\b"),
    ("eng2_noknow_de", "ENG-2", 1.0, r"\b(weiß (nichts|nix) wirklich|versteht (nichts|gar nichts)|denkt nicht)\b"),
    ("eng2_model_de", "ENG-2", 0.8, r"\b(sprachmodell|statistisches modell|muster aus)\w*"),
    ("eng2_person_de", "ENG-2", 0.7, r"\bwie ein mensch\b|\bvermenschlich\w*"),
    # ------------------------------------------------------------------ ENG-3 accept / revise / reject
    ("eng3_checked_en", "ENG-3", 1.0, r"\b(checked|looked (it )?up|double[- ]?checked|verified|cross[- ]?checked|fact[- ]?checked|compared (it )?with)\b"),
    ("eng3_wrong_en", "ENG-3", 0.8, r"\b(was|is|were|are) (wrong|incorrect|false|not (right|correct|true))\b|\b(wrong|incorrect) (date|year|number|fact|answer|info)s?\b"),
    ("eng3_invented_en", "ENG-3", 1.0, r"\b(invented|fabricated|hallucinat\w*|does ?n[o']?t exist|fake (source|link|quote))\b"),
    ("eng3_source_en", "ENG-3", 0.5, r"\b(source|textbook|my book|the book|encyclopedia|wikipedia|reference)s?\b"),
    ("eng3_matched_en", "ENG-3", 0.6, r"\b(facts? (matched|were right|checked out)|matched|corrected)\b"),
    ("eng3_checked_de", "ENG-3", 1.0, r"\b(nachgeprüft|nachgeschaut|nachgeschlagen|überprüft|verglichen)\b"),
    ("eng3_wrong_de", "ENG-3", 0.8, r"\b(falsch|stimmte? (auch )?nicht|nicht richtig|fehlerhaft|passte nicht)\b"),
    ("eng3_invented_de", "ENG-3", 1.0, r"\b(erfunden|ausgedacht|gibt es (gar )?nicht|existiert nicht)\b"),
    ("eng3_source_de", "ENG-3", 0.5, r"\b(quelle|schulbuch|im buch|lexikon|wikipedia|geschichtsbuch)\b"),
    ("eng3_matched_de", "ENG-3", 0.6, r"\b(fakten stimmten|korrigiert|stimmte)\b"),
    # ------------------------------------------------------------------ ENG-4 recommendations & perspective
    ("eng4_feed_en", "ENG-4", 0.7, r"\b(feed|algorithm|recommendations?|recommended|suggested videos?|for you page|fyp|up next)\b"),
    ("eng4_same_en", "ENG-4", 1.0, r"\b(same (kind|type|topic)s?|bubble|echo chamber|one side|(keeps?|kept) (pushing|showing))\b"),
    ("eng4_other_en", "ENG-4", 0.8, r"\b(other (opinions|views|perspectives)|different (view|opinion)s?|more balanced|balanced)\b"),
    ("eng4_feed_de", "ENG-4", 0.7, r"\b(feed|algorithmus|empfehlung\w*|vorgeschlagen\w*|für dich)\b"),
    ("eng4_same_de", "ENG-4", 1.0, r"\b(immer (nur )?(dasselbe|dieselbe\w*|das gleiche|die gleiche\w*)|blase|eine seite|immer wieder|hängt .{0,20}fest)\b"),
    ("eng4_other_de", "ENG-4", 0.8, r"\b(andere(n)? (meinung|sicht|seite|perspektive)\w*|ausgewogen\w*)\b"),
    # ------------------------------------------------------------------ ENG-5 energy & resources
    ("eng5_energy_en", "ENG-5", 1.0, r"\b(energy|electricity|water|carbon|co2|emissions?|data ?cent(re|er)s?)\b"),
    ("eng5_regen_en", "ENG-5", 0.6, r"\b(regenerat\w+|generating \w+ more|every run)\b"),
    ("eng5_res_en", "ENG-5", 0.8, r"\b(resources?|environment\w*|climate impact|footprint)\b"),
    ("eng5_energy_de", "ENG-5", 1.0, r"\b(strom|energie|wasser|co2|rechenzentr\w+|server)\b"),
    ("eng5_regen_de", "ENG-5", 0.6, r"\b(neu (zu )?generier\w*|durchlauf)\b"),
    ("eng5_res_de", "ENG-5", 0.8, r"\b(ressourcen|umwelt\w*|verbrauch\w*)\b"),
    # ------------------------------------------------------------------ ENG-6 bias amplification
    ("eng6_bias_en", "ENG-6", 1.0, r"\b(bias(ed)?|stereotyp\w*|prejudice\w*|clich(e|é)\w*|discriminat\w*|racis\w*|sexis\w*)\b"),
    ("eng6_onlygroup_en", "ENG-6", 0.7, r"\b(all|only|every) (the )?(\w+ )?(men|male|women|female|white)\b|\bwhite men\b|\b(made|making|turned) \w+ (\w+ )?(male|female|a man|women|men)\b"),
    ("eng6_gender_en", "ENG-6", 0.5, r"\b(gender|unfair to (women|girls|people))\b"),
    ("eng6_bias_de", "ENG-6", 1.0, r"\b(vorurteil\w*|klischee\w*|stereotyp\w*|diskriminier\w*|rassis\w*|sexis\w*)\b"),
    ("eng6_onlygroup_de", "ENG-6", 0.7, r"\b(nur|immer nur|alle) (\w+ )?(männer|frauen|weiße\w*)\b|\b(männlich|weiblich)\b|\bzum mann\b"),
    ("eng6_gender_de", "ENG-6", 0.5, r"\b(geschlecht\w*)\b"),
    # ------------------------------------------------------------------ ENG-7 ethics & values
    ("eng7_ethic_en", "ENG-7", 1.0, r"\b(dishonest|honest(?!ly)|unfair|cheat\w*|ethic\w*|moral\w*|dignity|privacy)\b"),
    ("eng7_wrongdo_en", "ENG-7", 0.9, r"\b(not okay|not ok|fake review|without asking|consent|hurts? (their|people)|harm\w*)\b"),
    ("eng7_rules_en", "ENG-7", 0.6, r"\b(class rules|values|allowed|nobody is harmed)\b"),
    ("eng7_ethic_de", "ENG-7", 1.0, r"\b(unehrlich|ehrlich(?! gesagt)|unfair|schummel\w*|ethisch\w*|moral\w*|würde|privatsphäre)\b"),
    ("eng7_wrongdo_de", "ENG-7", 0.9, r"\b(nicht ok|gefälscht\w*|ohne (zu )?fragen|verletzt (würde|privatsphäre))\b"),
    ("eng7_rules_de", "ENG-7", 0.6, r"\b(werte\w*|erlaubt|regeln|niemand wird geschadet)\b"),
    # ------------------------------------------------------------------ CRE-1 build on own ideas
    ("cre1_own_en", "CRE-1", 1.0, r"\b(my own (idea|argument|way|words|thoughts|story|plan|brainstorm)|own idea|my idea)\b"),
    ("cre1_angle_en", "CRE-1", 0.7, r"\b(built on|build on|new (angle|perspective|idea)s?|counter ?points?|brainstorm\w*|other perspectives)\b"),
    ("cre1_rewrote_en", "CRE-1", 0.7, r"\b(re-?wrote|in my own words|stronger)\b"),
    ("cre1_own_de", "CRE-1", 1.0, r"\b(meine? eigenen? (idee|argumentation|gliederung|worte|plan)\w*|eigene idee)\b"),
    ("cre1_angle_de", "CRE-1", 0.7, r"\b(neuen? (blickwinkel|ansatz|perspektive)|perspektiven|brainstorming|gegenargument\w*)\b"),
    ("cre1_rewrote_de", "CRE-1", 0.7, r"\b(umgeschrieben|eingebaut|verbunden|stärker zu machen)\b"),
    # ------------------------------------------------------------------ CRE-2 prototype & combine
    ("cre2_combine_en", "CRE-2", 1.0, r"\b(combin\w+|mash(ed)? ?up|mixed|merg\w+)\b"),
    ("cre2_proto_en", "CRE-2", 0.7, r"\b(prototyp\w*|mock-?ups?|drafts?|sketch\w*|layouts?|storyboard|visuali[sz]\w*|poster|logo)\b"),
    ("cre2_tools_en", "CRE-2", 0.6, r"\b(another|second|different|2|two) (tool|generator|image generator)s?\b"),
    ("cre2_combine_de", "CRE-2", 1.0, r"\b(kombinier\w*|gemischt|zusammengefügt)\b"),
    ("cre2_proto_de", "CRE-2", 0.7, r"\b(prototyp\w*|entw(u|ü)rf\w*|skizze\w*|layout\w*|storyboard|visualisier\w*|plakat\w*|logo|mock-?up)\b"),
    ("cre2_tools_de", "CRE-2", 0.6, r"\b(zweiten|anderen) (tool|generator)s?\b"),
    # ------------------------------------------------------------------ CRE-3 direct & refine
    ("cre3_refine_en", "CRE-3", 0.9, r"\b(feedback|refin\w+|tweak\w*|iterat\w+)\b"),
    ("cre3_prompt_en", "CRE-3", 0.5, r"\b(my prompt|instructions?|told it|asked it|specific)\b"),
    ("cre3_reflect_en", "CRE-3", 1.0, r"\b(ask me questions|only (give )?hints|reflect\w*)\b"),
    ("cre3_refine_de", "CRE-3", 0.9, r"\b(feedback|verfeiner\w*|überarbeit\w*|nachgefragt)\b"),
    ("cre3_prompt_de", "CRE-3", 0.5, r"\b(meinen prompt|anweisung\w*|gesagt,? sie soll|gebeten)\b"),
    ("cre3_reflect_de", "CRE-3", 1.0, r"\b(fragen (zu meiner lösung )?stellen|nur tipps|nachdenken|reflekt\w*|reflexion)\b"),
    # ------------------------------------------------------------------ CRE-4 authenticity & IP
    ("cre4_copy_en", "CRE-4", 1.0, r"\b(copy of|copied|plagiar\w*|stole|steal\w*|copyright|licen[cs]e\w*|credit\w*|citing|attribution)\b"),
    ("cre4_style_en", "CRE-4", 1.0, r"\b(artist'?s? style|style of|authorship|made with ai)\b"),
    ("cre4_own_en", "CRE-4", 0.6, r"\b(own work)\b"),
    ("cre4_copy_de", "CRE-4", 1.0, r"\b(kopie|kopiert|abgeschrieben|plagiat|urheberrecht\w*|lizenz|quellenangabe)\b"),
    ("cre4_style_de", "CRE-4", 1.0, r"\b(stil (von|eines)|künstler\w*|urheberschaft|mit ki erstellt|vermerkt)\b"),
    ("cre4_own_de", "CRE-4", 0.6, r"\b(eigene arbeit)\b"),
    # ------------------------------------------------------------------ MAN-1 use AI or not
    ("man1_opinion_en", "MAN-1", 1.0, r"\b(my opinion|opinion (essay|piece)|what i think)\b"),
    ("man1_point_en", "MAN-1", 1.0, r"\b(point of (this|the) (exercise|task)|practi[cs]\w* it myself)\b"),
    ("man1_should_en", "MAN-1", 1.0, r"\b(shouldn'?t write|ai shouldn'?t|useless|makes sense to use ai|ai is good)\b"),
    ("man1_task_en", "MAN-1", 0.6, r"\b(boring task|nature of the task)\b"),
    ("man1_opinion_de", "MAN-1", 1.0, r"\b(meine meinung|meinungs\w+|persönlich\w*|meine gefühle)\b"),
    ("man1_point_de", "MAN-1", 1.0, r"\b(selbst üb\w*|sinn der (übung|aufgabe)|dass ich es selbst)\b"),
    ("man1_should_de", "MAN-1", 1.0, r"\b(soll keine ki|sinnlos|lohnt sich ki|ki gut passt)\b"),
    ("man1_task_de", "MAN-1", 0.6, r"\b(stumpfe aufgabe|art der aufgabe)\b"),
    # ------------------------------------------------------------------ MAN-2 choose the right tool
    ("man2_switch_en", "MAN-2", 0.8, r"\b(switched|switch(ed)? (tools?|to)|instead|chose|picked)\b"),
    ("man2_better_en", "MAN-2", 1.0, r"\b(better (for|at) this|right (tool|system)|wrong tool|best tool|than the (chatbot|translator|generator|general chatbot|image tool))\b"),
    ("man2_tools_en", "MAN-2", 0.5, r"\b(translator|search engine|code assistant)\b"),
    ("man2_switch_de", "MAN-2", 0.8, r"\b(gewechselt|stattdessen|lieber|gewählt)\b"),
    ("man2_better_de", "MAN-2", 1.0, r"\b(besser geeignet|passende system|falsche werkzeug|richtige werkzeug|besser als)\b"),
    ("man2_tools_de", "MAN-2", 0.5, r"\b(übersetzer|suchmaschine|code-?assistent\w*|normale suche|übersetzer-app)\b"),
    # ------------------------------------------------------------------ MAN-3 automate or augment
    ("man3_letit_en", "MAN-3", 0.9, r"\b(let (it|the ai) (do|format|write|handle))\b"),
    ("man3_boring_en", "MAN-3", 0.7, r"\b(the boring|boilerplate|format the|bibliography)\b"),
    ("man3_myself_en", "MAN-3", 0.6, r"\b(did|do|wrote) the (main )?(analysis|logic|main part)\b"),
    ("man3_split_en", "MAN-3", 1.0, r"\b(split|broke|break|decompos\w*|divided)\b.{0,30}\b(steps|pieces|parts)\b|\binto (steps|pieces|parts)\b"),
    ("man3_auto_en", "MAN-3", 0.7, r"\b(automat\w+|augment\w*|only supported me|supported me)\b"),
    ("man3_letit_de", "MAN-3", 0.9, r"\b(formatieren lassen|machen lassen|schreiben lassen)\b"),
    ("man3_boring_de", "MAN-3", 0.7, r"\b(langweilig\w*|grundcode|formatier\w*|literaturliste)\b"),
    ("man3_myself_de", "MAN-3", 0.6, r"\b(analyse habe ich selbst|ich plane|selbst geschrieben)\b"),
    ("man3_split_de", "MAN-3", 1.0, r"\b(aufgeteilt|zerlegt|in (teile|schritte))\b"),
    ("man3_auto_de", "MAN-3", 0.7, r"\b(automatisch\w*|unterstützt)\b"),
    # ------------------------------------------------------------------ MAN-4 monitor AI use
    ("man4_during_en", "MAN-4", 0.8, r"\b(halfway|throughout|along the way|after a few rounds|at the end|kept checking|keep checking)\b"),
    ("man4_helped_en", "MAN-4", 1.0, r"\b(saving time|saved time|helped my learning|whether it helped|still helping|without understanding)\b"),
    ("man4_stop_en", "MAN-4", 0.8, r"\b(stopped|paused|stop using|kept a (short )?(log|record)|log of)\b"),
    ("man4_copy_en", "MAN-4", 0.8, r"\b(just copying)\b"),
    ("man4_during_de", "MAN-4", 0.8, r"\b(zwischendurch|während der (ganzen )?aufgabe|nach ein paar runden|am ende)\b"),
    ("man4_helped_de", "MAN-4", 1.0, r"\b(zeit spart|lernen geholfen|ohne zu verstehen|noch hilft)\b"),
    ("man4_stop_de", "MAN-4", 0.8, r"\b(aufgehört|pausiert|weggelassen|protokoll)\b"),
    ("man4_copy_de", "MAN-4", 0.8, r"\b(nur kopiere)\b"),
    # ------------------------------------------------------------------ SHA-1 purpose & limits
    ("sha1_docs_en", "SHA-1", 1.0, r"\b(info page|documentation|the docs|terms of use|description page)\b"),
    ("sha1_madefor_en", "SHA-1", 0.8, r"\b(made|built|designed|meant|intended) for (adults|shopping|simple|everyday)\b|\b(who (built|made) (it|this)|what it is for)\b"),
    ("sha1_cutoff_en", "SHA-1", 1.0, r"\b(trained (on data )?(until|till|up to)|only trained|knowledge cut-?off|data (only )?until)\b"),
    ("sha1_limits_en", "SHA-1", 0.7, r"\b(limits?|limitations|not meant for)\b"),
    ("sha1_docs_de", "SHA-1", 1.0, r"\b(infoseite|dokumentation|website steht|nutzungsbedingungen)\b"),
    ("sha1_madefor_de", "SHA-1", 0.8, r"\b(gedacht für|für erwachsene|gemacht für|wer die app gebaut|wofür)\b|\bist für \w+ gedacht\b"),
    ("sha1_cutoff_de", "SHA-1", 1.0, r"\b(trainiert (bis|ist)|daten (nur )?bis|veraltet\w*)\b"),
    ("sha1_limits_de", "SHA-1", 0.7, r"\b(grenzen|nicht dafür gemacht)\b"),
    # ------------------------------------------------------------------ SHA-2 test & evaluate
    ("sha2_test_en", "SHA-2", 1.0, r"\b(test(ed|ing)?|test cases?|test (questions|prompts))\b"),
    ("sha2_many_en", "SHA-2", 0.9, r"\b(\d+|several|many|a few|ten) (different )?(prompts|questions|tests?)\b|\btried\b"),
    ("sha2_criteria_en", "SHA-2", 1.0, r"\b(criteria|expected (output|result|answer)s?|known answers?|counted)\b"),
    ("sha2_fail_en", "SHA-2", 1.0, r"\b(fails?|failed|pass(ed|es)?) (my |the )?(test|criteria|\d+)\b"),
    ("sha2_test_de", "SHA-2", 1.0, r"\b(getestet|testprompts|testfäll\w*|testfragen|vielfalts-test|test)\b"),
    ("sha2_many_de", "SHA-2", 0.9, r"\b(\d+|ein paar|mehrere) (prompts|testfragen|fragen|aufgaben)\b|\bausprobiert\b"),
    ("sha2_criteria_de", "SHA-2", 1.0, r"\b(kriterien|erwartete\w* (ergebnis|lösung)\w*|bekannten lösungen|gezählt)\b"),
    ("sha2_fail_de", "SHA-2", 1.0, r"\b(durchgefallen|besteht .{0,20}nicht)\b"),
    # ------------------------------------------------------------------ SHA-3 data shapes behaviour
    ("sha3_data_en", "SHA-3", 1.0, r"\b(training data|training set|training examples|dataset|data set|trained on|learned from|it was fed)\b"),
    ("sha3_diverse_en", "SHA-3", 0.8, r"\b(more diverse|diversity|unbalanced|imbalanced|representative)\b"),
    ("sha3_select_en", "SHA-3", 1.0, r"\b(data selection|data sources?|which data|choose the (training )?examples|one part of the world|mostly english)\b"),
    ("sha3_data_de", "SHA-3", 1.0, r"\b(trainingsdaten|datensatz|trainingsbeispiele|gefüttert|gelernt hat)\b"),
    ("sha3_diverse_de", "SHA-3", 0.8, r"\b(vielfältiger\w*|unausgewogen\w*)\b"),
    ("sha3_select_de", "SHA-3", 1.0, r"\b(datenauswahl|welchen daten|einem teil der welt|englische seiten)\b"),
    # ------------------------------------------------------------------ SHA-4 improve for well-being
    ("sha4_improve_en", "SHA-4", 0.8, r"\b(improve (this|the|it)|would improve|make it better|proposed|suggested a change)\b"),
    ("sha4_wellbeing_en", "SHA-4", 1.0, r"\b(well-?being|mental health|breaks|screen-?time|accessib\w*|dyslexia|for everyone|common good)\b"),
    ("sha4_feedback_en", "SHA-4", 0.9, r"\b(feedback to|sent feedback|developers|user feedback)\b"),
    ("sha4_improve_de", "SHA-4", 0.8, r"\b(verbesser\w*|vorgeschlagen|umbauen)\b"),
    ("sha4_wellbeing_de", "SHA-4", 1.0, r"\b(wohlbefinden|wohl aller|pausen|bildschirmzeit|barrierefrei\w*|leseschwäche|für alle|nicht allen|gemeinwohl|gesellschaft\w*)\b"),
    ("sha4_feedback_de", "SHA-4", 0.9, r"\b(feedback geschickt|an die entwickler|der app feedback|nutzerfeedback)\b"),
]
# fmt: on

# Words that show a reason is about the AI output / the task at all (OUT_OF_SCOPE detection).
SCOPE_WORDS = re.compile(
    r"\b(ai|ki|bot|chatbot|chatgpt|tool|app|answer|antwort|output|ergebnis|result|text|bild|image|picture|pic|"
    r"source|quelle|prompt\w*|translat\w*|übersetz\w*|fact\w*|fakt\w*|info\w*|essay|aufsatz|code|feed|video\w*|"
    r"recommend\w*|empfehl\w*|wrong|falsch|right|richtig|correct|korrekt|stimm\w*|check\w*|prüf\w*|"
    r"chang\w*|geändert|änder\w*|rewr\w*|schreib\w*|wrote|written|generat\w*|data|daten|model\w*|algorithm\w*|"
    r"task|aufgabe|homework|hausaufgabe|summary|zusammenfassung|search|suche|book|buch|date|datum|year|jahr)\b",
    re.I)


@dataclass(frozen=True)
class Cue:
    id: str
    competence_id: str
    domain: str
    weight: float
    pattern: re.Pattern


@dataclass(frozen=True)
class CueHit:
    cue_id: str
    competence_id: str
    domain: str
    weight: float
    span: str
    start: int
    end: int


@lru_cache(maxsize=1)
def cues() -> tuple[Cue, ...]:
    valid = set(framework.competence_ids())
    out = []
    seen = set()
    for cid, comp, w, rx in CUES_RAW:
        if comp not in valid:
            raise ValueError(f"cue {cid} -> unknown competence {comp}")
        if cid in seen:
            raise ValueError(f"duplicate cue id {cid}")
        seen.add(cid)
        out.append(Cue(f"cue_{cid}", comp, comp[:3], w, re.compile(rx, re.I)))
    return tuple(out)


@lru_cache(maxsize=1)
def cues_by_id() -> dict[str, Cue]:
    return {c.id: c for c in cues()}


def match(text: str) -> list[CueHit]:
    """All cue hits in `text` with exact character offsets into `text`."""
    return list(_match_cached(text or ""))


@lru_cache(maxsize=8192)
def _match_cached(text: str) -> tuple[CueHit, ...]:
    if not text:
        return ()
    hits: list[CueHit] = []
    for c in cues():
        for m in c.pattern.finditer(text):
            if m.end() > m.start():
                hits.append(CueHit(c.id, c.competence_id, c.domain, c.weight, text[m.start():m.end()], m.start(), m.end()))
                break  # one hit per cue is enough evidence; avoids over-counting repeated words
    return tuple(sorted(hits, key=lambda h: (h.start, h.cue_id)))


def domain_scores(hits: list[CueHit]) -> dict[str, float]:
    s = {d: 0.0 for d in framework.DOMAINS}
    for h in hits:
        s[h.domain] += h.weight
    return s


def competence_scores(hits: list[CueHit]) -> dict[str, float]:
    s: dict[str, float] = {}
    for h in hits:
        s[h.competence_id] = s.get(h.competence_id, 0.0) + h.weight
    return s


def rule_probs(hits: list[CueHit], smoothing: float = 0.25) -> dict[str, float]:
    """Domain distribution from cue weights; uniform when nothing matched."""
    s = domain_scores(hits)
    tot = sum(s.values()) + smoothing * len(s)
    return {d: (v + smoothing) / tot for d, v in s.items()}


def in_scope(text: str) -> bool:
    return bool(SCOPE_WORDS.search(text or ""))


THEMES: dict[str, tuple[str, str]] = {
    "ai_made": ("erkennt KI-generierte Inhalte", "spots AI-made content"), "is_ai": ("erkennt, dass KI im Spiel ist", "notices AI is involved"),
    "hidden": ("KI im Hintergrund", "AI behind the scenes"), "real_site": ("KI vs. echte Quelle", "AI vs. real source"), "real": ("KI vs. echte Quelle", "AI vs. real source"),
    "predict": ("KI sagt Wahrscheinliches voraus", "AI predicts likely words"), "nofeel": ("KI hat keine Gefühle", "AI has no feelings"),
    "noknow": ("KI versteht nicht wirklich", "AI doesn't really understand"), "model": ("Sprachmodell / Muster", "language model / patterns"),
    "person": ("keine Vermenschlichung", "no anthropomorphism"), "prob": ("Wahrscheinlichkeiten", "probabilities"),
    "checked": ("Quelle geprüft", "checked a source"), "wrong": ("Fehler gefunden", "found an error"),
    "invented": ("erfundene Quelle erkannt", "spotted a made-up source"), "source": ("Quelle genannt", "named a source"),
    "matched": ("Abgleich mit Quelle", "matched against source"), "feed": ("Empfehlungs-Feed", "recommendation feed"),
    "same": ("Filterblase", "filter bubble"), "other": ("andere Perspektiven gesucht", "sought other views"),
    "energy": ("Energie / Wasser", "energy / water"), "regen": ("weniger neu generieren", "fewer regenerations"),
    "res": ("Ressourcen & Umwelt", "resources & environment"), "bias": ("Vorurteil erkannt", "spotted bias"),
    "onlygroup": ("einseitige Darstellung", "one-sided depiction"), "gender": ("Geschlechterrollen", "gender roles"),
    "ethic": ("Ehrlichkeit & Fairness", "honesty & fairness"), "wrongdo": ("Fehlverhalten abgelehnt", "refused misuse"),
    "rules": ("Regeln & Werte", "rules & values"), "own": ("eigene Idee bewahrt", "kept own idea"),
    "angle": ("neuer Blickwinkel", "new angle"), "rewrote": ("selbst umgeschrieben", "rewrote it"),
    "combine": ("Werkzeuge kombiniert", "combined tools"), "proto": ("Entwurf / Prototyp", "draft / prototype"),
    "tools": ("zweites Werkzeug", "second tool"), "refine": ("Feedback & Verfeinern", "feedback & refining"),
    "prompt": ("genauere Anweisung", "more specific prompt"), "reflect": ("KI zum Nachdenken genutzt", "AI used for reflection"),
    "copy": ("Kopie / Urheberrecht", "copying / copyright"), "style": ("Stil & Urheberschaft", "style & authorship"),
    "opinion": ("eigene Meinung", "own opinion"), "point": ("Sinn der Aufgabe", "purpose of the task"),
    "should": ("KI sinnvoll oder nicht", "AI suitable or not"), "task": ("Art der Aufgabe", "nature of the task"),
    "switch": ("Werkzeug gewechselt", "switched tools"), "better": ("passenderes Werkzeug", "better-suited tool"),
    "letit": ("Routine an KI abgegeben", "delegated routine work"), "boring": ("Routineaufgabe", "routine task"),
    "myself": ("Kernarbeit selbst gemacht", "did the core work"), "split": ("Aufgabe zerlegt", "decomposed the task"),
    "auto": ("automatisieren vs. unterstützen", "automate vs. augment"), "during": ("Nutzung beobachtet", "monitored use"),
    "helped": ("Nutzen überprüft", "checked the benefit"), "stop": ("KI-Nutzung gestoppt", "stopped using AI"),
    "docs": ("Doku gelesen", "read the docs"), "madefor": ("Zielgruppe des Systems", "intended users"),
    "cutoff": ("Wissensstand / Aktualität", "knowledge cut-off"), "limits": ("Grenzen des Systems", "system limits"),
    "test": ("getestet", "tested it"), "many": ("mehrere Prompts", "several prompts"), "criteria": ("Kriterien / erwartete Ergebnisse", "criteria / expected results"),
    "fail": ("Test nicht bestanden", "failed a test"), "data": ("Trainingsdaten", "training data"),
    "diverse": ("vielfältigere Daten", "more diverse data"), "select": ("Datenauswahl", "data selection"),
    "improve": ("Verbesserung vorgeschlagen", "proposed improvement"), "wellbeing": ("Wohlbefinden & Zugang", "well-being & access"),
    "feedback": ("Feedback an Entwickler", "feedback to developers"),
}


def theme_key(cue_id: str) -> str:
    """cue_eng3_checked_en -> 'checked'."""
    parts = cue_id.split("_")
    return "_".join(parts[2:-1]) if len(parts) >= 4 else cue_id


def human_label(cue_id: str, lang: str = "en") -> str:
    """Aggregated cue theme label for the dashboard (never raw reason text)."""
    de, en = THEMES.get(theme_key(cue_id), (cue_id, cue_id))
    return de if lang == "de" else en

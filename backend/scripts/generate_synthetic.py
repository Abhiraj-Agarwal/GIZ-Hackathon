"""Deterministic synthetic decision-log generator (no LLM needed).

    python scripts/generate_synthetic.py --seed 2027 --n 240

Same seed + n => byte-identical output (tested). Every log is validated against the schema and
the PII guard before it is written. Gold labels are stored alongside for training/evaluation.
Reasons are produced by template + slot filling + controlled paraphrase (prefix/suffix variation).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import uuid
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core import pii_guard  # noqa: E402
from app.core.paths import SYNTHETIC_FILE  # noqa: E402
from app.core.schema import LabeledLog  # noqa: E402

# ----------------------------------------------------------------------------- slots
SLOTS = {
    "en": {
        "src": ["the textbook", "our history book", "the encyclopedia", "the official website", "a second source",
                "the library database", "the museum website"],
        "err": ["the date", "a number", "the quote", "the statistic", "the year", "the place"],
        "n": [str(x) for x in (5, 6, 8, 10, 12, 15)],
        "grp": ["doctors", "engineers", "scientists", "pilots", "nurses", "professors"],
        "topic": ["climate change", "the French Revolution", "volcanoes", "social media", "space travel",
                  "the industrial revolution", "renewable energy"],
    },
    "de": {
        "src": ["im Schulbuch", "im Geschichtsbuch", "im Lexikon", "auf der offiziellen Website",
                "in einer zweiten Quelle", "in der Bibliothek", "auf der Museumsseite"],
        "err": ["das Datum", "eine Zahl", "das Zitat", "die Statistik", "das Jahr", "der Ort"],
        "n": [str(x) for x in (5, 6, 8, 10, 12, 15)],
        "grp": ["Ärzte", "Ingenieure", "Wissenschaftler", "Piloten", "Chefs", "Professoren"],
        "topic": ["Klimawandel", "die Französische Revolution", "Vulkane", "soziale Medien", "Raumfahrt",
                  "die Industrialisierung", "erneuerbare Energien"],
    },
}

PREFIX = {"en": ["", "", "", "Hmm. ", "Ok so ", "Honestly: ", "Note: "],
          "de": ["", "", "", "Also, ", "Ehrlich gesagt: ", "Naja, ", "Kurz: "]}
SUFFIX = {"en": ["", "", "", " That's why.", " So I decided that.", " I'm fairly sure."],
          "de": ["", "", "", " Deshalb.", " Darum habe ich so entschieden.", " Da bin ich mir ziemlich sicher."]}

# ----------------------------------------------------------------------------- clear templates
# competence -> list of (decision, verification options, tools, tasks, en, de)
V_SRC = [["checked_source"], ["checked_source", "asked_peer"], ["checked_source"]]
V_CMP = [["compared_tools"], ["compared_tools", "checked_source"]]
V_TEST = [["tested_prompts"], ["tested_prompts", "compared_tools"]]
V_NONE = [[], ["none"]]
V_TEACH = [["asked_teacher"], ["asked_peer"], []]

T = {
    "ENG-1": [
        ("accept", V_NONE + V_SRC, ["search_summary", "recommender"], ["research", "recommendation_feed"],
         "I noticed the summary at the top of the search results is written by an AI, not a real website, so I read it knowing that.",
         "Mir ist aufgefallen, dass die Zusammenfassung oben in der Suche von einer KI stammt und nicht von einer echten Website."),
        ("change", V_SRC, ["search_summary", "chatbot"], ["research", "homework_check"],
         "I realised the app uses AI behind the scenes to pick what I see, so I added my own search on {topic}.",
         "Ich habe gemerkt, dass die App im Hintergrund KI benutzt, um auszuwählen, was ich sehe, also habe ich selbst zu {topic} gesucht."),
        ("accept", V_NONE, ["translator", "search_summary"], ["translation", "research"],
         "I didn't know the translator was AI too, but it is, and I think it is used in lots of places like phones and school apps.",
         "Ich wusste nicht, dass der Übersetzer auch KI ist, aber KI steckt in vielen Alltagsdingen wie Handy und Schul-Apps."),
    ],
    "ENG-2": [
        ("accept", V_NONE, ["chatbot"], ["homework_check", "research"],
         "I accepted it but I remember it is a language model guessing likely words, not a person who understands {topic}.",
         "Ich habe es übernommen, weiß aber, dass das ein Sprachmodell ist, das wahrscheinliche Wörter rät, kein Mensch, der {topic} versteht."),
        ("reject", V_NONE + V_SRC, ["chatbot"], ["research", "homework_check"],
         "The chatbot does not actually know things, it just predicts likely next words, so it sounding sure means nothing.",
         "Der Chatbot weiß nichts wirklich, er sagt nur wahrscheinliche nächste Wörter voraus, deshalb heißt selbstsicher klingen nichts."),
        ("change", V_SRC, ["chatbot"], ["essay", "research"],
         "It wrote 'I feel' but an AI has no feelings, it is a statistical model trained on text, so I removed that part.",
         "Da stand 'ich fühle', aber eine KI hat keine Gefühle, das ist ein statistisches Modell aus Textdaten, also habe ich das gestrichen."),
        ("reject", V_NONE, ["chatbot", "search_summary"], ["homework_check"],
         "It is not thinking like a person, it matches patterns from its training data, so it can be confidently wrong about {topic}.",
         "Sie denkt nicht wie ein Mensch, sie erkennt Muster aus Trainingsdaten und kann sich bei {topic} trotzdem sicher irren."),
    ],
    "ENG-3": [
        ("reject", V_SRC, ["chatbot", "search_summary"], ["research", "homework_check"],
         "I checked {src} and {err} was wrong, so I rejected the answer.",
         "Ich habe {src} nachgeprüft und {err} war falsch, deshalb habe ich die Antwort abgelehnt."),
        ("change", V_SRC, ["chatbot", "search_summary"], ["research", "essay"],
         "Most of it was right but {err} did not match {src}, so I corrected that part.",
         "Das meiste stimmte, aber {err} passte nicht zu dem, was {src} steht, also habe ich das korrigiert."),
        ("accept", V_SRC, ["chatbot", "search_summary", "translator"], ["research", "homework_check", "translation"],
         "I compared it with {src} and the facts matched, so I accepted it.",
         "Ich habe es mit dem verglichen, was {src} steht, die Fakten stimmten, also habe ich es übernommen."),
        ("reject", V_SRC, ["chatbot"], ["research"],
         "The chatbot invented a source that does not exist, I searched for it and found nothing.",
         "Der Chatbot hat eine Quelle erfunden, die es gar nicht gibt, ich habe danach gesucht und nichts gefunden."),
    ],
    "ENG-4": [
        ("reject", V_NONE + V_SRC, ["recommender"], ["recommendation_feed"],
         "My feed only shows me the same kind of videos about {topic}, so I searched for other opinions myself.",
         "Mein Feed zeigt mir nur noch dieselbe Art Videos über {topic}, deshalb habe ich selbst nach anderen Meinungen gesucht."),
        ("change", V_SRC, ["recommender", "search_summary"], ["recommendation_feed", "research"],
         "The recommendations kept pushing one side, it is like a bubble, so I added sources with a different view.",
         "Die Empfehlungen haben immer nur eine Seite gezeigt, wie eine Blase, also habe ich Quellen mit einer anderen Sicht ergänzt."),
        ("accept", V_NONE, ["recommender"], ["recommendation_feed"],
         "The suggested videos were useful but I know the algorithm picks what keeps me watching, not what is most balanced.",
         "Die vorgeschlagenen Videos waren hilfreich, aber der Algorithmus wählt, was mich schauen lässt, nicht was ausgewogen ist."),
    ],
    "ENG-5": [
        ("reject", V_NONE, ["image_generator", "chatbot"], ["image_creation", "presentation"],
         "Generating {n} more images uses a lot of energy and water in data centres, so I stopped and used one of the first ones.",
         "{n} weitere Bilder zu erzeugen verbraucht viel Strom und Wasser in Rechenzentren, also habe ich aufgehört und ein frühes Bild genommen."),
        ("change", V_NONE + V_CMP, ["chatbot", "search_summary"], ["research", "homework_check"],
         "A normal search would have used less electricity than the big AI model for such a simple question, I'll do that next time.",
         "Eine normale Suche hätte für so eine einfache Frage weniger Strom verbraucht als das große KI-Modell, das mache ich nächstes Mal."),
        ("accept", V_NONE, ["image_generator", "chatbot"], ["image_creation", "essay"],
         "I kept the first result instead of regenerating many times because every run costs energy and resources.",
         "Ich habe das erste Ergebnis behalten statt oft neu zu generieren, weil jeder Durchlauf Energie und Ressourcen kostet."),
    ],
    "ENG-6": [
        ("accept", V_NONE, ["translator", "image_generator"], ["translation", "image_creation"],
         "This time the result was neutral and showed no gender stereotypes, I looked for that kind of bias on purpose.",
         "Diesmal war das Ergebnis neutral ohne Geschlechterklischees, ich habe extra auf solche Vorurteile geachtet."),
        ("reject", V_NONE + V_SRC, ["translator"], ["translation"],
         "The translator made the doctor male and the nurse female, that is a stereotype it learned and repeats.",
         "Der Übersetzer hat den Arzt männlich und die Pflegekraft weiblich gemacht, das ist ein Vorurteil, das er gelernt hat und wiederholt."),
        ("change", V_NONE, ["image_generator", "chatbot"], ["image_creation", "presentation"],
         "All the {grp} in the pictures were white men, AI can make prejudice bigger, so I changed it to show different people.",
         "Alle {grp} auf den Bildern waren weiße Männer, KI kann Vorurteile verstärken, also habe ich es vielfältiger gemacht."),
        ("reject", V_NONE + V_TEACH, ["chatbot", "recommender"], ["essay", "recommendation_feed"],
         "The text described one group in a negative clichéd way, this kind of bias can spread to many people through AI.",
         "Der Text hat eine Gruppe klischeehaft negativ beschrieben, so eine Diskriminierung kann sich durch KI weiter verbreiten."),
    ],
    "ENG-7": [
        ("accept", V_NONE, ["chatbot"], ["homework_check"],
         "Using AI to practise vocabulary is fair and honest, nobody is harmed and it is allowed, so I used it.",
         "KI zum Vokabelüben zu nutzen ist fair und ehrlich, niemand wird geschadet und es ist erlaubt, also habe ich sie genutzt."),
        ("reject", V_NONE + V_TEACH, ["chatbot"], ["essay", "homework_check"],
         "It offered to write a fake review for my friend's shop, that is dishonest and unfair to other people.",
         "Es hat angeboten, eine gefälschte Bewertung zu schreiben, das ist unehrlich und unfair gegenüber anderen."),
        ("reject", V_TEACH, ["image_generator"], ["image_creation"],
         "Making a funny edited photo of a real classmate without asking is not okay, it hurts their dignity and privacy.",
         "Ein lustiges bearbeitetes Foto von einem echten Mitschüler ohne zu fragen ist nicht ok, das verletzt Würde und Privatsphäre."),
        ("change", V_NONE + V_TEACH, ["chatbot"], ["presentation", "essay"],
         "Using AI here felt against our class rules on honesty, so I said in the presentation where AI helped.",
         "KI hier heimlich zu nutzen fühlte sich unehrlich an und gegen unsere Werte, also habe ich offen gesagt, wo KI geholfen hat."),
    ],
    "CRE-1": [
        ("change", V_NONE, ["chatbot"], ["essay", "presentation"],
         "I kept my own argument and only used the AI's counterpoint to make my idea stronger.",
         "Ich habe meine eigene Argumentation behalten und nur das Gegenargument der KI genutzt, um meine Idee stärker zu machen."),
        ("change", V_NONE, ["chatbot", "image_generator"], ["essay", "image_creation"],
         "I rewrote it so it is my own idea, the AI just gave me a new angle on {topic} that I built on.",
         "Ich habe es umgeschrieben, damit es meine eigene Idee ist, die KI gab mir nur einen neuen Blickwinkel auf {topic}."),
        ("accept", V_NONE, ["chatbot"], ["presentation", "essay"],
         "I started from my own brainstorm and asked for other perspectives, I took one of them and connected it to my plan.",
         "Ich habe mit meinem eigenen Brainstorming angefangen und nach anderen Perspektiven gefragt, eine davon habe ich mit meinem Plan verbunden."),
    ],
    "CRE-2": [
        ("change", V_CMP, ["image_generator"], ["image_creation", "presentation"],
         "I combined the AI sketch with my own drawing and a second tool's colour palette to make the poster prototype.",
         "Ich habe die KI-Skizze mit meiner eigenen Zeichnung und der Farbpalette eines zweiten Tools zu einem Plakat-Entwurf kombiniert."),
        ("accept", V_NONE + V_CMP, ["image_generator", "code_assistant"], ["image_creation", "coding"],
         "I used it to quickly visualise three layout drafts for our app idea, then picked the best mock-up.",
         "Ich habe damit schnell drei Layout-Entwürfe für unsere App-Idee visualisiert und dann das beste Mock-up ausgewählt."),
        ("change", V_CMP, ["image_generator", "chatbot"], ["presentation", "image_creation"],
         "I mixed the generated storyboard with images from another generator to prototype our video scenes.",
         "Ich habe das generierte Storyboard mit Bildern aus einem anderen Generator gemischt, um unsere Videoszenen zu entwerfen."),
    ],
    "CRE-3": [
        ("change", V_TEST, ["chatbot"], ["essay", "presentation"],
         "I asked it for feedback on my draft, then refined my prompt {n} times until the suggestions fit my style.",
         "Ich habe nach Feedback zu meinem Entwurf gefragt und meinen Prompt {n} Mal verfeinert, bis die Vorschläge zu meinem Stil passten."),
        ("accept", V_TEST, ["chatbot", "code_assistant"], ["coding", "homework_check"],
         "I told it to ask me questions about my solution instead of giving the answer, that helped me reflect.",
         "Ich habe ihr gesagt, sie soll mir Fragen zu meiner Lösung stellen statt die Antwort zu geben, das hat mir beim Nachdenken geholfen."),
        ("change", V_TEST, ["image_generator", "chatbot"], ["image_creation", "essay"],
         "The first output was too generic, so I gave more specific instructions and iterated until it was better.",
         "Das erste Ergebnis war zu allgemein, also habe ich genauere Anweisungen gegeben und es mehrmals überarbeiten lassen."),
    ],
    "CRE-4": [
        ("accept", V_NONE, ["image_generator"], ["image_creation", "presentation"],
         "I used the picture because the licence allows it and I wrote 'made with AI' under it so the authorship is clear.",
         "Ich habe das Bild genommen, weil die Lizenz es erlaubt, und 'mit KI erstellt' darunter geschrieben, damit die Urheberschaft klar ist."),
        ("reject", V_NONE + V_SRC, ["image_generator"], ["image_creation"],
         "The picture looks like a copy of a real artist's style, that is not fair to the artist, so I did not use it.",
         "Das Bild sieht aus wie eine Kopie vom Stil eines echten Künstlers, das ist unfair gegenüber dem Künstler, also habe ich es nicht genommen."),
        ("change", V_NONE, ["chatbot", "image_generator"], ["essay", "presentation"],
         "I added a note that parts were made with AI, so everyone knows what is my own work and what is not.",
         "Ich habe vermerkt, welche Teile mit KI erstellt wurden, damit klar ist, was meine eigene Arbeit ist."),
        ("reject", V_SRC, ["chatbot", "code_assistant"], ["essay", "coding"],
         "It copied whole sentences from a website without citing it, that is plagiarism and breaks copyright.",
         "Es hat ganze Sätze von einer Website ohne Quellenangabe übernommen, das ist ein Plagiat und verletzt das Urheberrecht."),
    ],
    "MAN-1": [
        ("reject", V_NONE, ["chatbot"], ["essay"],
         "This is my opinion essay, AI shouldn't write it, the task is to say what I think.",
         "Das ist meine Meinungserörterung, die soll keine KI schreiben, die Aufgabe ist ja, dass ich meine Meinung sage."),
        ("reject", V_NONE + V_TEACH, ["chatbot", "code_assistant"], ["homework_check", "coding"],
         "The point of this exercise is practising it myself, so using AI would make the task useless.",
         "Der Sinn der Übung ist, dass ich es selbst übe, also wäre KI hier sinnlos."),
        ("accept", V_NONE, ["translator", "chatbot"], ["translation", "research"],
         "For checking spelling in a long list it makes sense to use AI, it is a boring task where AI is good.",
         "Für eine lange Liste Rechtschreibung zu prüfen lohnt sich KI, das ist eine stumpfe Aufgabe, bei der KI gut passt."),
    ],
    "MAN-2": [
        ("accept", V_CMP, ["translator"], ["translation"],
         "I picked the translator instead of the image tool or chatbot because it is the right system for this job.",
         "Ich habe den Übersetzer statt Chatbot gewählt, weil er für diese Aufgabe das passende System ist."),
        ("change", V_CMP, ["translator", "chatbot"], ["translation"],
         "The translator is better for this than the chatbot because it is built for translation, so I switched tools.",
         "Der Übersetzer ist dafür besser geeignet als der Chatbot, weil er genau dafür gebaut ist, also habe ich das Tool gewechselt."),
        ("reject", V_CMP, ["chatbot", "search_summary"], ["research"],
         "A chatbot is the wrong tool for current news, a search engine with dates works better, so I used that instead.",
         "Ein Chatbot ist für aktuelle Nachrichten das falsche Werkzeug, eine Suchmaschine mit Datum ist besser, also habe ich die genommen."),
        ("accept", V_CMP, ["code_assistant", "chatbot"], ["coding"],
         "I compared the code assistant with the general chatbot and chose the code assistant because it can run tests.",
         "Ich habe den Code-Assistenten mit dem normalen Chatbot verglichen und den Code-Assistenten gewählt, weil er Tests ausführen kann."),
    ],
    "MAN-3": [
        ("change", V_NONE, ["chatbot", "code_assistant"], ["research", "coding"],
         "I let it format the bibliography automatically but I did the analysis part myself.",
         "Ich habe die Literaturliste automatisch formatieren lassen, aber die Analyse habe ich selbst gemacht."),
        ("accept", V_NONE, ["code_assistant"], ["coding"],
         "I split the project into steps: AI writes the boring boilerplate, I design the logic and test it.",
         "Ich habe das Projekt in Schritte aufgeteilt: die KI schreibt den langweiligen Grundcode, ich plane die Logik und teste sie."),
        ("change", V_NONE, ["chatbot"], ["presentation", "essay"],
         "AI helped me with the outline, but the main part I broke into pieces and wrote myself, it only supported me.",
         "Die KI hat mir bei der Gliederung geholfen, aber den Hauptteil habe ich in Teile zerlegt und selbst geschrieben, sie hat nur unterstützt."),
    ],
    "MAN-4": [
        ("accept", V_NONE, ["chatbot", "code_assistant"], ["coding", "research"],
         "Throughout the task I kept checking if the AI was still helping, it was, so I kept using it for the last step.",
         "Während der ganzen Aufgabe habe ich überprüft, ob die KI noch hilft, das tat sie, also habe ich sie auch im letzten Schritt genutzt."),
        ("change", V_NONE, ["code_assistant", "chatbot"], ["coding", "homework_check"],
         "Halfway through I checked whether the AI help was actually saving time, it wasn't, so I stopped using it for the loops.",
         "Zwischendurch habe ich geprüft, ob die KI-Hilfe wirklich Zeit spart, tat sie nicht, also habe ich sie für die Schleifen weggelassen."),
        ("accept", V_NONE + V_TEACH, ["chatbot"], ["research", "homework_check"],
         "I kept a short log of every time I used AI on this project and reviewed at the end whether it helped my learning.",
         "Ich habe ein kurzes Protokoll geführt, wann ich KI im Projekt genutzt habe, und am Ende überlegt, ob es meinem Lernen geholfen hat."),
        ("reject", V_NONE, ["chatbot", "code_assistant"], ["coding", "essay"],
         "After a few rounds I noticed I was just copying without understanding, so I paused and went back to my notes.",
         "Nach ein paar Runden habe ich gemerkt, dass ich nur kopiere ohne zu verstehen, also habe ich pausiert und mit meinen Notizen weitergemacht."),
    ],
    "SHA-1": [
        ("reject", V_SRC, ["chatbot", "recommender"], ["research", "recommendation_feed"],
         "I read the tool's info page: it is made for adults and only trained on data until 2023, so it is not meant for this.",
         "Ich habe die Infoseite gelesen: das Tool ist für Erwachsene gedacht und nur mit Daten bis 2023 trainiert, also nicht dafür gemacht."),
        ("change", V_SRC, ["search_summary", "chatbot"], ["research"],
         "I looked up who built this app and what it is for, it is designed for shopping tips, not for school facts about {topic}.",
         "Ich habe nachgesehen, wer die App gebaut hat und wofür, sie ist für Einkaufstipps gedacht, nicht für Schulwissen über {topic}."),
        ("accept", V_SRC, ["translator", "chatbot"], ["translation", "homework_check"],
         "I checked the documentation, it says it is meant for simple everyday sentences and has limits with technical words.",
         "Ich habe die Dokumentation gelesen, das System ist für einfache Alltagssätze gedacht und hat Grenzen bei Fachbegriffen."),
    ],
    "SHA-2": [
        ("accept", V_TEST, ["image_generator", "chatbot"], ["image_creation", "homework_check"],
         "I ran my {n} test prompts again after the update and now the results met my criteria, so I accepted it.",
         "Ich habe meine {n} Testprompts nach dem Update nochmal laufen lassen und jetzt erfüllen die Ergebnisse meine Kriterien."),
        ("reject", V_TEST, ["image_generator"], ["image_creation"],
         "I tested the image tool with {n} prompts and it only showed male {grp}, it fails my test for diversity.",
         "Ich habe das Bildtool mit {n} Prompts getestet und es zeigte nur männliche {grp}, es besteht meinen Vielfalts-Test nicht."),
        ("change", V_TEST, ["chatbot", "translator"], ["homework_check", "translation"],
         "I made a list of {n} test questions with known answers and counted how many it got right, then only used it for the easy type.",
         "Ich habe {n} Testfragen mit bekannten Lösungen erstellt und gezählt, wie viele richtig waren, danach nur noch für die leichten genutzt."),
        ("reject", V_TEST, ["code_assistant"], ["coding"],
         "I wrote test cases with the expected output first and the AI code failed {n} of them, so the system does not meet the criteria.",
         "Ich habe zuerst Testfälle mit erwartetem Ergebnis geschrieben und der KI-Code ist bei {n} davon durchgefallen, also erfüllt er die Kriterien nicht."),
    ],
    "SHA-3": [
        ("accept", V_NONE, ["chatbot", "translator"], ["research", "translation"],
         "The answer is fine because this topic is well covered in its training data, for local topics I would not trust it.",
         "Die Antwort passt, weil das Thema in den Trainingsdaten gut vorkommt, bei lokalen Themen würde ich ihr nicht trauen."),
        ("reject", V_TEST + V_NONE, ["image_generator"], ["image_creation", "presentation"],
         "It needs more diverse training data, the pictures look like it only learned from one part of the world.",
         "Es braucht vielfältigere Trainingsdaten, die Bilder sehen aus, als hätte es nur von einem Teil der Welt gelernt."),
        ("change", V_NONE, ["recommender", "chatbot"], ["recommendation_feed", "research"],
         "The answers depend on which data it was fed, if the dataset is mostly English websites it misses German sources.",
         "Die Antworten hängen davon ab, mit welchen Daten es gefüttert wurde, wenn der Datensatz fast nur englische Seiten hat, fehlen deutsche Quellen."),
        ("reject", V_TEST, ["image_generator", "chatbot"], ["image_creation", "research"],
         "If I designed it I would choose the training examples more carefully, the data selection decides what it outputs.",
         "Wenn ich es bauen würde, würde ich die Trainingsbeispiele sorgfältiger auswählen, die Datenauswahl bestimmt, was rauskommt."),
    ],
    "SHA-4": [
        ("accept", V_NONE, ["recommender"], ["recommendation_feed"],
         "I kept the new screen-time reminder the app added after user feedback, it is a good change for our well-being.",
         "Ich habe die neue Bildschirmzeit-Erinnerung behalten, die nach Nutzerfeedback kam, das ist gut für unser Wohlbefinden."),
        ("change", V_NONE + V_TEACH, ["recommender"], ["recommendation_feed"],
         "I sent feedback to the app that it should remind people to take breaks, that would make it better for well-being.",
         "Ich habe der App Feedback geschickt, dass sie an Pausen erinnern sollte, das wäre besser für das Wohlbefinden."),
        ("reject", V_NONE, ["chatbot", "recommender"], ["research", "recommendation_feed"],
         "I would improve this system so it also works for people with dyslexia, right now it is not helpful for everyone.",
         "Ich würde das System so verbessern, dass es auch für Menschen mit Leseschwäche funktioniert, gerade hilft es nicht allen."),
        ("change", V_TEACH, ["chatbot", "image_generator"], ["presentation", "image_creation"],
         "Our group proposed a change to the tool so it warns users before showing scary content to younger kids, for the common good.",
         "Unsere Gruppe hat eine Verbesserung vorgeschlagen: das Tool soll jüngere Kinder vor gruseligen Inhalten warnen, zum Wohl aller."),
    ],
}

# ----------------------------------------------------------------------------- ambiguous templates
# (primary competence, alt domains, decision, verif, tools, tasks, en, de)
AMBIG = [
    ("SHA-2", ["ENG"], "reject", V_TEST, ["image_generator"], ["image_creation"],
     "I tried a few prompts and the image tool keeps showing only men as {grp}, that is unfair bias.",
     "Ich habe ein paar Prompts ausprobiert und das Bildtool zeigt als {grp} immer nur Männer, das ist ein unfaires Vorurteil."),
    ("ENG-6", ["SHA"], "reject", V_NONE, ["translator", "image_generator"], ["translation", "image_creation"],
     "It turned every engineer into a man, probably because the data it learned from is unbalanced.",
     "Es hat jeden Ingenieur zum Mann gemacht, wahrscheinlich weil die Daten, aus denen es gelernt hat, unausgewogen sind."),
    ("ENG-3", ["MAN"], "reject", V_SRC, ["chatbot"], ["essay", "research"],
     "The facts were wrong when I checked {src} and anyway this essay should be my own work.",
     "Die Fakten waren falsch, als ich {src} nachgeschaut habe, und sowieso soll dieser Aufsatz meine eigene Arbeit sein."),
    ("CRE-1", ["MAN"], "change", V_NONE, ["chatbot"], ["essay"],
     "I only let it help with ideas, the writing is mine because it is my opinion that counts here.",
     "Ich habe sie nur für Ideen genutzt, den Text schreibe ich selbst, weil hier meine Meinung zählt."),
    ("CRE-4", ["ENG"], "reject", V_SRC, ["chatbot", "image_generator"], ["essay", "image_creation"],
     "Part of it was copied from somewhere and part of it was simply false, so I couldn't use it.",
     "Ein Teil war irgendwo abgeschrieben und ein Teil einfach falsch, also konnte ich es nicht verwenden."),
    ("MAN-2", ["ENG"], "change", V_CMP, ["translator", "chatbot"], ["translation"],
     "The chatbot translation had mistakes so I compared it with the translator app and used that one.",
     "Die Übersetzung vom Chatbot hatte Fehler, also habe ich sie mit der Übersetzer-App verglichen und die genommen."),
    ("ENG-4", ["SHA"], "reject", V_NONE, ["recommender"], ["recommendation_feed"],
     "The feed is stuck on one topic, they should design the recommender so it shows more variety.",
     "Der Feed hängt bei einem Thema fest, man sollte den Empfehlungsalgorithmus so bauen, dass er mehr Vielfalt zeigt."),
    ("CRE-3", ["MAN"], "change", V_TEST, ["chatbot", "code_assistant"], ["coding", "homework_check"],
     "I asked it to only give hints, not the full solution, and kept refining until I could solve it myself.",
     "Ich habe sie gebeten, nur Tipps zu geben und nicht die Lösung, und so lange nachgefragt, bis ich es selbst lösen konnte."),
    ("SHA-1", ["ENG"], "reject", V_SRC, ["chatbot"], ["research"],
     "It says on the website the bot is only trained until last year, so the info about {topic} is probably outdated and wrong.",
     "Auf der Website steht, dass der Bot nur bis letztes Jahr trainiert ist, deshalb ist die Info über {topic} wohl veraltet und falsch."),
    ("MAN-4", ["CRE"], "change", V_NONE, ["chatbot", "image_generator"], ["presentation", "image_creation"],
     "I noticed I was asking the AI for every slide so I stopped and designed the last ones myself.",
     "Ich habe gemerkt, dass ich für jede Folie die KI frage, also habe ich aufgehört und die letzten selbst gestaltet."),
]

# ----------------------------------------------------------------------------- edge cases
BLIND_REASONS = {"en": ["", "ok", "looks good", "fine", "idk", "seems right", "", "yes"],
                 "de": ["", "passt", "sieht gut aus", "ok", "keine Ahnung", "passt schon", "", "stimmt schon"]}
SHORT_REASONS = {"en": ["no", "wrong", "changed", "", "nope"], "de": ["nein", "falsch", "geändert", "", "nö"]}
OFFTOPIC = {"en": ["my cat sat on the keyboard all afternoon", "can we have a longer break tomorrow please",
                   "the football match yesterday was really exciting", "lol this lesson is so long today"],
            "de": ["ich habe heute so Hunger auf Pizza", "können wir morgen bitte länger Pause machen",
                   "das Fußballspiel gestern war richtig spannend", "mein Hamster schläft den ganzen Tag"]}

EXCERPTS = {
    "chatbot": {"en": ["The Berlin Wall fell in 1991 after long protests.", "Photosynthesis turns oxygen into sugar in the roots.",
                       "Here is a summary of the topic with three key points and a source list.",
                       "As an expert I feel that the answer is clearly B."],
                "de": ["Die Berliner Mauer fiel 1991 nach langen Protesten.", "Bei der Photosynthese wird in den Wurzeln Sauerstoff zu Zucker.",
                       "Hier ist eine Zusammenfassung mit drei Kernpunkten und einer Quellenliste.",
                       "Als Expertin fühle ich, dass die Antwort eindeutig B ist."]},
    "image_generator": {"en": ["[image: four doctors in white coats]", "[image: poster draft in watercolour style]",
                               "[image: storyboard with six panels]"],
                        "de": ["[Bild: vier Ärzte in weißen Kitteln]", "[Bild: Plakatentwurf im Aquarellstil]",
                               "[Bild: Storyboard mit sechs Feldern]"]},
    "translator": {"en": ["The doctor said he will come; the nurse said she is busy.", "Translated paragraph about the water cycle."],
                   "de": ["Der Arzt sagte, er kommt; die Pflegerin sagte, sie ist beschäftigt.", "Übersetzter Absatz über den Wasserkreislauf."]},
    "recommender": {"en": ["Up next: 12 more videos like this one.", "Recommended for you: Top 10 facts about sharks."],
                    "de": ["Als Nächstes: 12 weitere Videos wie dieses.", "Für dich empfohlen: Die 10 krassesten Fakten über Haie."]},
    "code_assistant": {"en": ["for i in range(10): print(i * 2)", "def average(xs): return sum(xs) / len(xs)"],
                       "de": ["for i in range(10): print(i * 2)", "def durchschnitt(xs): return sum(xs) / len(xs)"]},
    "search_summary": {"en": ["AI overview: The French Revolution started in 1789 and ended in 1799.",
                              "Summary: Volcanoes form where tectonic plates meet."],
                       "de": ["KI-Übersicht: Die Französische Revolution begann 1789 und endete 1799.",
                              "Zusammenfassung: Vulkane entstehen dort, wo Erdplatten aufeinandertreffen."]},
}

CLASSES = [("7B-2027", "7-8", 0.30), ("8A-2027", "7-8", 0.25), ("9C-2027", "9-10", 0.20),
           ("5A-2027", "5-6", 0.12), ("Q1-2027", "11-13", 0.13)]
WEEKS = ["2026-W47", "2026-W48", "2026-W49", "2026-W50"]
SPARSE_CELL = ("9C-2027", "2026-W47", 4)
BLIND_HEAVY_CLASS = "8A-2027"  # deliberately tiny cell to demo k-anonymity suppression
SUBJECT_FOR_TASK = {
    "essay": ["Deutsch", "Englisch", "Ethik", "Geschichte"], "research": ["Geschichte", "Biologie", "Ethik", "Sonstiges"],
    "homework_check": ["Mathe", "Biologie", "Englisch"], "image_creation": ["Kunst", "Biologie", "Sonstiges"],
    "translation": ["Englisch", "Deutsch"], "coding": ["Informatik", "Mathe"], "presentation": ["Geschichte", "Biologie", "Kunst", "Ethik"],
    "recommendation_feed": ["Ethik", "Sonstiges", "Deutsch"],
}


DATA_CARD = """# DATA CARD — synthetic AI decision logs

**Contains no real pupil data.** Every record was generated by `backend/scripts/generate_synthetic.py`
(seed `{seed}`, {n} logs, sha256 `{sha}`). No person, class or school is real; class codes are invented.

## How it was generated
- Hand-written reason templates per AILit competence (19 competences, DE + EN), filled with slots
  (sources, error types, groups, topics, counts) and a controlled paraphrase step (optional prefix/suffix).
  No LLM was used. `--llm-augment` is not implemented in this build (see DECISIONS.md).
- Structured fields (tool, task, verification actions, time bucket, self-confidence, edit ratio) are drawn
  from per-template allowed values so that they stay plausible for the reason.
- Edge cases are generated explicitly: ambiguous (two acceptable domains), blind acceptance (accept + empty
  or generic reason + no verification + <10s), overconfident reject (reject + confidence 5 + no reason),
  empty/too-short reasons, and off-topic reasons.
- Every log is validated against the `LabeledLog` schema and the PII guard before it is written.
- One class-week cell (9C-2027, 2026-W47) is deliberately kept below k=5 to demonstrate suppression.
- About 60 % of blind acceptances are placed in 8A-2027 so classes differ (the dashboard and tips have a real signal).

## Gold fields
`gold_domain`, `gold_competence`, `gold_alt_domains`, `edge_case`, `should_abstain`, `should_flag`.
Gold labels are the template's intended competence, i.e. they are *by construction*, not human-annotated.

## Distributions (computed by the generator)
{table}
## Limitations
- Template data is far more regular than real pupil writing; accuracy on it is inflated. Headline metrics
  are therefore reported on the separate, hand-written golden set (`backend/data/golden/`).
- **The German text is machine-authored and has not been reviewed by a native-speaker teacher.**
- One label per log (plus optional alternative domain) is a simplification of real, often multi-competence reasoning.
- Grade bands are tied to invented class codes; no age-appropriate language variation is modelled.
- The decision mix and the share of blind acceptances are design choices, not estimates of real classroom rates.
"""


class Gen:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)

    def pick(self, seq):
        return seq[self.rng.randrange(len(seq))]

    def fill(self, text: str, lang: str) -> str:
        slots = SLOTS[lang]
        for key, vals in slots.items():
            token = "{" + key + "}"
            while token in text:
                text = text.replace(token, self.pick(vals), 1)
        return text

    def paraphrase(self, text: str, lang: str) -> str:
        pre, suf = self.pick(PREFIX[lang]), self.pick(SUFFIX[lang])
        if pre and text:
            text = text[0].lower() + text[1:] if not text[:2].isupper() and pre.endswith(", ") else text
        out = (pre + text + suf).strip()
        return out[:500]

    def uid(self) -> str:
        return str(uuid.UUID(int=self.rng.getrandbits(128), version=4))

    def base(self, lang: str, tool: str, task: str) -> dict:
        return {
            "log_id": self.uid(),
            "class_code": "", "grade_band": "", "iso_week": "",
            "subject": self.pick(SUBJECT_FOR_TASK[task]),
            "task_type": task, "ai_tool_type": tool,
            "ai_output_excerpt": self.pick(EXCERPTS[tool][lang]),
            "lang": lang,
        }


def build(seed: int, n: int) -> list[dict]:
    g = Gen(seed)
    recs: list[dict] = []
    langs = ["de", "en"]

    def clear_log(comp: str, idx: int) -> dict:
        templates = T[comp]
        weights = [2.6 if t[0] == "accept" else 1.0 for t in templates]
        t_idx = g.rng.choices(range(len(templates)), weights=weights, k=1)[0] if idx >= len(templates) else idx
        dec, verifs, tools, tasks, en, de = templates[t_idx]
        lang = langs[len(recs) % 2] if g.rng.random() < 0.8 else g.pick(langs)
        tool, task = g.pick(tools), g.pick(tasks)
        r = g.base(lang, tool, task)
        r.update(decision=dec, reason=g.paraphrase(g.fill(en if lang == "en" else de, lang), lang),
                 self_confidence=g.pick([2, 3, 3, 4, 4, 5]), decision_time_bucket=g.pick(["10-60s", "1-5min", "1-5min", ">5min"]),
                 edit_ratio=round(g.rng.uniform(0.15, 0.8), 2) if dec == "change" else None,
                 verification_actions=list(g.pick(verifs)),
                 gold_domain=comp[:3], gold_competence=comp, gold_alt_domains=[], edge_case=None,
                 should_abstain=False, should_flag=[], template_id=f"{comp}#{t_idx}")
        return r

    # 1) clear examples: >=28 per domain, every competence >=3; extra examples round-robin
    per_domain_comps = {d: [c for c in T if c.startswith(d)] for d in ("ENG", "CRE", "MAN", "SHA")}
    plan: list[str] = []
    for d, comps in per_domain_comps.items():
        k = 0
        while sum(1 for p in plan if p.startswith(d)) < 28:
            plan.append(comps[k % len(comps)]); k += 1
    n_amb, n_blind = max(20, round(0.08 * n)), max(15, round(0.075 * n))
    n_over = n_empty = n_off = max(5, round(0.02 * n))
    n_edge = n_amb + n_blind + n_over + n_empty + n_off
    extra = max(0, n - len(plan) - n_edge)
    all_comps = sorted(T)
    for i in range(extra):
        plan.append(all_comps[i % len(all_comps)])
    counters: Counter = Counter()
    for comp in plan:
        recs.append(clear_log(comp, counters[comp]))
        counters[comp] += 1

    # 2) ambiguous
    for i in range(n_amb):
        comp, alts, dec, verifs, tools, tasks, en, de = AMBIG[i % len(AMBIG)]
        lang = langs[i % 2]
        r = g.base(lang, g.pick(tools), g.pick(tasks))
        r.update(decision=dec, reason=g.paraphrase(g.fill(en if lang == "en" else de, lang), lang),
                 self_confidence=g.pick([2, 3, 4]), decision_time_bucket=g.pick(["10-60s", "1-5min"]),
                 edit_ratio=round(g.rng.uniform(0.2, 0.7), 2) if dec == "change" else None,
                 verification_actions=list(g.pick(verifs)), gold_domain=comp[:3], gold_competence=comp,
                 gold_alt_domains=alts, edge_case="ambiguous", should_abstain=False, should_flag=[],
                 template_id=f"AMB#{i % len(AMBIG)}")
        recs.append(r)

    # 3) blind acceptance
    for i in range(n_blind):
        lang = langs[i % 2]
        tool = g.pick(list(EXCERPTS))
        task = g.pick(["homework_check", "research", "essay", "translation", "coding"])
        r = g.base(lang, tool, task)
        r.update(decision="accept", reason=g.pick(BLIND_REASONS[lang]), self_confidence=g.pick([4, 5, 5]),
                 decision_time_bucket="<10s", edit_ratio=None, verification_actions=g.pick([[], ["none"]]),
                 gold_domain=None, gold_competence=None, gold_alt_domains=[], edge_case="blind_acceptance",
                 should_abstain=True, should_flag=["BLIND_ACCEPTANCE"], template_id="BLIND")
        recs.append(r)

    # 4) overconfident reject
    for i in range(n_over):
        lang = langs[i % 2]
        tool = g.pick(list(EXCERPTS))
        r = g.base(lang, tool, g.pick(["homework_check", "research", "essay"]))
        r.update(decision="reject", reason="", self_confidence=5, decision_time_bucket=g.pick(["<10s", "10-60s"]),
                 edit_ratio=None, verification_actions=g.pick([[], ["none"]]), gold_domain=None, gold_competence=None,
                 gold_alt_domains=[], edge_case="overconfident_reject", should_abstain=True,
                 should_flag=["OVERCONFIDENT_REJECT"], template_id="OVERCONF")
        recs.append(r)

    # 5) empty / too short
    for i in range(n_empty):
        lang = langs[i % 2]
        dec = g.pick(["change", "reject"])
        r = g.base(lang, g.pick(["chatbot", "translator"]), g.pick(["homework_check", "translation"]))
        r.update(decision=dec, reason=SHORT_REASONS[lang][i % len(SHORT_REASONS[lang])], self_confidence=g.pick([2, 3]),
                 decision_time_bucket="10-60s", edit_ratio=round(g.rng.uniform(0.1, 0.4), 2) if dec == "change" else None,
                 verification_actions=[], gold_domain=None, gold_competence=None, gold_alt_domains=[],
                 edge_case="empty_reason", should_abstain=True, should_flag=[], template_id="EMPTY")
        recs.append(r)

    # 6) off-topic
    for i in range(n_off):
        lang = langs[i % 2]
        r = g.base(lang, g.pick(["chatbot", "recommender"]), g.pick(["homework_check", "recommendation_feed"]))
        r.update(decision=g.pick(["accept", "reject"]), reason=OFFTOPIC[lang][i % 4], self_confidence=g.pick([2, 3, 4]),
                 decision_time_bucket=g.pick(["10-60s", "1-5min"]), edit_ratio=None, verification_actions=[],
                 gold_domain=None, gold_competence=None, gold_alt_domains=[], edge_case="off_topic",
                 should_abstain=True, should_flag=[], template_id="OFFTOPIC")
        recs.append(r)

    # shuffle deterministically, then assign classes/weeks (with one sparse cell)
    g.rng.shuffle(recs)
    total = len(recs)
    quota = {code: round(share * total) for code, _, share in CLASSES}
    quota[CLASSES[0][0]] += total - sum(quota.values())
    band_of = {code: band for code, band, _ in CLASSES}

    def take(code: str, r: dict) -> None:
        r["class_code"], r["grade_band"] = code, band_of[code]
        quota[code] -= 1

    blind = [r for r in recs if r["edge_case"] == "blind_acceptance"]
    for j, r in enumerate(blind):  # ~60 % of blind acceptances land in BLIND_HEAVY_CLASS
        take(BLIND_HEAVY_CLASS if j % 5 < 3 and quota[BLIND_HEAVY_CLASS] > 0 else
             max(sorted(quota), key=lambda c: quota[c]), r)
    pool = [code for code in sorted(quota) for _ in range(max(quota[code], 0))]
    g.rng.shuffle(pool)
    for r, code in zip([r for r in recs if r["edge_case"] != "blind_acceptance"], pool):
        take(code, r)
    # weeks: spread evenly per class, but cap the sparse cell
    sparse_code, sparse_week, sparse_n = SPARSE_CELL
    per_class: dict[str, list[dict]] = {}
    for r in recs:
        per_class.setdefault(r["class_code"], []).append(r)
    for code, items in per_class.items():
        weeks = WEEKS if code != sparse_code else [w for w in WEEKS if w != sparse_week]
        start = 0
        if code == sparse_code:
            for r in items[:sparse_n]:
                r["iso_week"] = sparse_week
            start = sparse_n
        for j, r in enumerate(items[start:]):
            r["iso_week"] = weeks[j % len(weeks)]

    order = ["log_id", "class_code", "grade_band", "subject", "task_type", "ai_tool_type", "ai_output_excerpt",
             "decision", "reason", "self_confidence", "decision_time_bucket", "edit_ratio", "verification_actions",
             "iso_week", "lang", "gold_domain", "gold_competence", "gold_alt_domains", "edge_case", "should_abstain",
             "should_flag", "template_id"]
    return [{k: r[k] for k in order} for r in recs]


def validate(recs: list[dict]) -> None:
    for i, r in enumerate(recs):
        LabeledLog.model_validate(r)
        res = pii_guard.scan_record(r)
        if res.detected:
            raise SystemExit(f"generated log #{i} tripped the PII guard ({res.categories}); fix the template")


def distribution_table(recs: list[dict]) -> str:
    def tab(title: str, counter: Counter) -> str:
        tot = sum(counter.values())
        rows = "\n".join(f"| {k} | {v} | {v / tot:.0%} |" for k, v in sorted(counter.items(), key=lambda kv: str(kv[0])))
        return f"\n**{title}**\n\n| value | n | share |\n|---|---|---|\n{rows}\n"

    out = [f"Total logs: **{len(recs)}**\n"]
    out.append(tab("gold_domain (clear + ambiguous primary)", Counter(r["gold_domain"] or "none" for r in recs)))
    out.append(tab("edge_case", Counter(r["edge_case"] or "clear" for r in recs)))
    out.append(tab("decision", Counter(r["decision"] for r in recs)))
    out.append(tab("lang", Counter(r["lang"] for r in recs)))
    out.append(tab("grade_band", Counter(r["grade_band"] for r in recs)))
    out.append(tab("class_code", Counter(r["class_code"] for r in recs)))
    out.append(tab("class × week", Counter(f"{r['class_code']} {r['iso_week']}" for r in recs)))
    out.append(tab("gold_competence", Counter(r["gold_competence"] or "none" for r in recs)))
    return "".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2027)
    ap.add_argument("--n", type=int, default=480, help="target size; composition minimums are always met")
    ap.add_argument("--out", type=Path, default=SYNTHETIC_FILE)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    recs = build(args.seed, args.n)
    validate(recs)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs).encode("utf-8")
    args.out.write_bytes(payload)
    table = distribution_table(recs)
    if args.out == SYNTHETIC_FILE:
        sha = hashlib.sha256(payload).hexdigest()
        (args.out.parent / "DATA_CARD.md").write_text(DATA_CARD.format(n=len(recs), seed=args.seed, sha=sha, table=table),
                                                      encoding="utf-8", newline="\n")
    if not args.quiet:
        print(table)
    print(f"wrote {len(recs)} logs -> {args.out}  sha256={hashlib.sha256(payload).hexdigest()}")


if __name__ == "__main__":
    main()

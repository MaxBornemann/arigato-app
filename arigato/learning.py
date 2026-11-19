"""Lern- und Auswertungslogik – das „Gehirn“ der App.

Hier stehen alle Lernregeln. Das Modul benutzt KEIN Streamlit, damit wir
jede Regel mit pytest prüfen können, ohne die Oberfläche zu starten (CQ-02).

Die drei zentralen Regeln (bitte so auch im Bericht dokumentieren):

1. Lesehilfen-Regel (Schwerpunkt Gruppe 2)
   Jedes Wort hat eine Hilfestufe von 0 bis 3:
     0 = Volle Hilfe:  Furigana über Kanji + Romaji-Zeile
     1 = Furigana:     nur Furigana, Romaji ausgeblendet
     2 = Auf Abruf:    nichts sichtbar, Knopf „Lesehilfe zeigen“
     3 = Ohne Hilfe:   keine Lesehilfe mehr (Wort gilt als sicher)
   - Richtig OHNE Hilfe                -> eine Stufe höher (weniger Hilfe)
   - Richtig MIT abgerufener Hilfe     -> Stufe bleibt
     („Hilfe“ = Knopf „Lesehilfe zeigen“ ODER Knopf „Eselsbrücke“)
   - Falsch oder „Weiß ich nicht“      -> eine Stufe tiefer (mehr Hilfe)

2. Wiederholungs-Regel (GF-05)
   Ein falsch beantwortetes Wort kommt nach WIEDERHOLUNG_ABSTAND anderen
   Aufgaben in derselben Sitzung noch einmal dran.

3. Auswahl der nächsten Aufgabe
   Zuerst fällige Wiederholungen, dann Wörter mit der niedrigsten Hilfestufe
   (also die schwierigsten). Dasselbe Wort kommt nie zweimal direkt hintereinander.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum

from arigato.content import Word

MIN_STUFE = 0
MAX_STUFE = 3
WIEDERHOLUNG_ABSTAND = 2  # nach wie vielen Aufgaben ein Fehler wiederkommt
ANZAHL_OPTIONEN = 4  # 1 richtige + 3 falsche Antworten

STUFEN_NAMEN = {
    0: "Volle Hilfe",
    1: "Furigana",
    2: "Auf Abruf",
    3: "Ohne Hilfe",
}


# ---------------------------------------------------------------------------
# Datenstrukturen
# ---------------------------------------------------------------------------


@dataclass
class WordProgress:
    """Dauerhafter Fortschritt für EIN Wort (wird gespeichert)."""

    stufe: int = MIN_STUFE
    gesehen: int = 0
    richtig: int = 0
    falsch: int = 0


@dataclass(frozen=True)
class ReadingAids:
    """Welche Lesehilfen in der Oberfläche sichtbar sind."""

    furigana: bool  # Hiragana-Lesung über den Kanji
    romaji: bool  # Lateinische Umschrift des ganzen Satzes
    on_demand: bool  # Gibt es den Knopf „Lesehilfe zeigen“?


@dataclass(frozen=True)
class Task:
    """Eine einzelne Aufgabe: Was bedeutet das markierte Wort?"""

    word_id: str
    optionen: tuple[str, ...]
    richtiger_index: int
    stufe: int  # Hilfestufe zum Zeitpunkt der Aufgabe
    ist_wiederholung: bool = False


class Ergebnis(str, Enum):
    """Mögliche Ergebnisse einer Antwortauswertung."""

    RICHTIG = "richtig"
    RICHTIG_MIT_HILFE = "richtig_mit_hilfe"
    FALSCH = "falsch"
    UNBEKANNT = "unbekannt"  # „Weiß ich nicht“ gedrückt
    LEER = "leer"  # nichts ausgewählt
    UNGUELTIG = "ungueltig"  # Antwort passt zu keiner Option


@dataclass(frozen=True)
class Feedback:
    """Rückmeldung an die lernende Person (GF-04)."""

    ergebnis: Ergebnis
    titel: str
    text: str
    stufe_alt: int
    stufe_neu: int
    stimmung: str  # Stimmung des Maskottchens: "froh", "denkt", "traurig"

    @property
    def zaehlt(self) -> bool:
        """False bei leerer/ungültiger Eingabe – dann geht es nicht weiter."""
        return self.ergebnis not in (Ergebnis.LEER, Ergebnis.UNGUELTIG)


@dataclass
class Session:
    """Zustand EINER Übungssitzung (lebt nur im Arbeitsspeicher).

    Wird bewusst getrennt vom dauerhaften Fortschritt gehalten (CQ-04):
    Eine neue Sitzung startet immer frisch.
    """

    laenge: int
    lektion_id: str | None = None  # None = gemischte Wiederholung
    erledigt: int = 0
    # word_id -> wie viele Aufgaben noch bis zur Wiederholung
    wiederholungen: dict[str, int] = field(default_factory=dict)
    gezeigt: list[str] = field(default_factory=list)
    ergebnisse: list[tuple[str, Ergebnis]] = field(default_factory=list)

    @property
    def fertig(self) -> bool:
        return self.erledigt >= self.laenge


# ---------------------------------------------------------------------------
# Regel 1: Lesehilfen
# ---------------------------------------------------------------------------


def aids_for_level(stufe: int) -> ReadingAids:
    """Gibt zurück, welche Lesehilfen bei einer Hilfestufe sichtbar sind.

    Args:
        stufe: Hilfestufe 0–3 (Werte außerhalb werden begrenzt).
    """
    stufe = clamp_stufe(stufe)
    return ReadingAids(
        furigana=stufe <= 1,
        romaji=stufe == 0,
        on_demand=stufe == 2,
    )


def clamp_stufe(stufe: int) -> int:
    """Begrenzt eine Stufe auf den erlaubten Bereich 0–3."""
    return max(MIN_STUFE, min(MAX_STUFE, stufe))


def next_level(stufe: int, ergebnis: Ergebnis) -> int:
    """Berechnet die neue Hilfestufe nach einer Antwort (Lesehilfen-Regel)."""
    if ergebnis == Ergebnis.RICHTIG:
        return clamp_stufe(stufe + 1)
    if ergebnis in (Ergebnis.FALSCH, Ergebnis.UNBEKANNT):
        return clamp_stufe(stufe - 1)
    # RICHTIG_MIT_HILFE, LEER, UNGUELTIG: Stufe bleibt gleich
    return stufe


# ---------------------------------------------------------------------------
# Regel 3: Nächste Aufgabe auswählen
# ---------------------------------------------------------------------------


def make_options(word: Word, alle: list[Word], rng: random.Random) -> tuple[list[str], int]:
    """Erstellt die Antwortoptionen: richtige Bedeutung + 3 Ablenker.

    Returns:
        (optionen, index_der_richtigen_antwort)
    """
    ablenker = sorted({w.bedeutung for w in alle if w.bedeutung != word.bedeutung})
    gewaehlt = rng.sample(ablenker, k=min(ANZAHL_OPTIONEN - 1, len(ablenker)))
    optionen = [word.bedeutung, *gewaehlt]
    rng.shuffle(optionen)
    return optionen, optionen.index(word.bedeutung)


def choose_next_task(
    session: Session,
    words: list[Word],
    progress: dict[str, WordProgress],
    rng: random.Random,
    alle_woerter: list[Word] | None = None,
) -> Task:
    """Wählt die nächste Aufgabe nach Regel 2 und 3.

    Args:
        session:  aktuelle Sitzung (wird hier NICHT verändert)
        words:    Wörter, aus denen die Aufgabe gewählt wird (z. B. eine Lektion)
        alle_woerter: Wörter für die falschen Antwortoptionen. Standard: `words`.
                  Eine Lektion hat nur 3 Wörter – für 4 Optionen brauchen wir mehr.
        progress: gespeicherter Fortschritt je Wort-ID
        rng:      Zufallsgenerator (in Tests mit festem Startwert)
    """
    letztes = session.gezeigt[-1] if session.gezeigt else None
    nach_id = {w.id: w for w in words}

    # a) Fällige Wiederholung? (Countdown abgelaufen und nicht direkt hintereinander)
    faellig = [
        wid
        for wid, rest in session.wiederholungen.items()
        if rest <= 0 and wid != letztes and wid in nach_id
    ]
    if faellig:
        wort = nach_id[faellig[0]]
        ist_wiederholung = True
    else:
        # b) Sonst: Kandidaten ohne das letzte Wort; neue Wörter dieser
        #    Sitzung bevorzugen, dann niedrigste Hilfestufe.
        kandidaten = [w for w in words if w.id != letztes]

        def sortierschluessel(w: Word) -> tuple[int, int, float]:
            schon_gezeigt = 1 if w.id in session.gezeigt else 0
            stufe = progress.get(w.id, WordProgress()).stufe
            return (schon_gezeigt, stufe, rng.random())

        wort = min(kandidaten, key=sortierschluessel)
        ist_wiederholung = False

    optionen, richtig = make_options(wort, alle_woerter or words, rng)
    stufe = progress.get(wort.id, WordProgress()).stufe
    return Task(
        word_id=wort.id,
        optionen=tuple(optionen),
        richtiger_index=richtig,
        stufe=stufe,
        ist_wiederholung=ist_wiederholung,
    )


# ---------------------------------------------------------------------------
# Auswertung und Feedback
# ---------------------------------------------------------------------------


def classify_answer(
    task: Task, auswahl: int | None, hilfe_genutzt: bool, weiss_nicht: bool = False
) -> Ergebnis:
    """Bestimmt das Ergebnis einer Antwort (GF-03).

    Args:
        task:          die gestellte Aufgabe
        auswahl:       Index der gewählten Option oder None (nichts gewählt)
        hilfe_genutzt: wurde „Lesehilfe zeigen“ gedrückt?
        weiss_nicht:   wurde „Weiß ich nicht“ gedrückt?
    """
    if weiss_nicht:
        return Ergebnis.UNBEKANNT
    if auswahl is None:
        return Ergebnis.LEER
    if not 0 <= auswahl < len(task.optionen):
        return Ergebnis.UNGUELTIG
    if auswahl != task.richtiger_index:
        return Ergebnis.FALSCH
    return Ergebnis.RICHTIG_MIT_HILFE if hilfe_genutzt else Ergebnis.RICHTIG


def build_feedback(task: Task, word: Word, ergebnis: Ergebnis, auswahl: int | None) -> Feedback:
    """Formuliert eine erklärende Rückmeldung (GF-04)."""
    alt = task.stufe
    neu = next_level(alt, ergebnis)
    loesung = f"**{word.wort}** ({word.lesung}, *{word.romaji}*) heißt **{word.bedeutung}**."

    if ergebnis == Ergebnis.LEER:
        return Feedback(
            ergebnis,
            "Noch keine Antwort",
            "Wähle bitte zuerst eine Antwort aus – oder drücke „Weiß ich nicht“.",
            alt,
            alt,
            "denkt",
        )
    if ergebnis == Ergebnis.UNGUELTIG:
        return Feedback(
            ergebnis,
            "Ungültige Antwort",
            "Diese Antwort gehört nicht zur Aufgabe. Bitte wähle eine der angezeigten Optionen.",
            alt,
            alt,
            "denkt",
        )

    if ergebnis == Ergebnis.RICHTIG:
        titel = "Richtig! すごい！"
        text = f"{loesung} Du hast es ohne Lesehilfe und ohne Eselsbrücke geschafft."
        stimmung = "froh"
    elif ergebnis == Ergebnis.RICHTIG_MIT_HILFE:
        titel = "Richtig – mit Lesehilfe"
        text = (
            f"{loesung} Du hast eine Hilfe benutzt (Lesehilfe oder Eselsbrücke), "
            "deshalb bleibt die Hilfestufe gleich. Versuch es beim nächsten Mal ohne!"
        )
        stimmung = "froh"
    elif ergebnis == Ergebnis.UNBEKANNT:
        titel = "Kein Problem – jetzt weißt du es!"
        text = f"{loesung} 💡 {word.merkhilfe}"
        stimmung = "denkt"
    else:  # FALSCH
        gewaehlt = task.optionen[auswahl] if auswahl is not None else "?"
        titel = "Leider nicht ganz"
        text = f"Du hast „{gewaehlt}“ gewählt. {loesung} 💡 {word.merkhilfe}"
        stimmung = "traurig"

    if neu < alt:
        text += " Du bekommst bei diesem Wort wieder etwas mehr Lesehilfe."
    elif neu > alt:
        text += f" Neue Hilfestufe: {STUFEN_NAMEN[neu]}."
    if ergebnis in (Ergebnis.FALSCH, Ergebnis.UNBEKANNT):
        text += " Das Wort kommt in dieser Sitzung gleich noch einmal."

    return Feedback(ergebnis, titel, text, alt, neu, stimmung)


def apply_answer(
    session: Session,
    progress: dict[str, WordProgress],
    task: Task,
    feedback: Feedback,
) -> None:
    """Überträgt eine gezählte Antwort in Sitzung und Fortschritt.

    Verändert `session` und `progress` direkt. Leere/ungültige Antworten
    werden ignoriert (sie zählen nicht als Versuch).
    """
    if not feedback.zaehlt:
        return

    wp = progress.setdefault(task.word_id, WordProgress())
    wp.gesehen += 1
    wp.stufe = feedback.stufe_neu
    if feedback.ergebnis in (Ergebnis.RICHTIG, Ergebnis.RICHTIG_MIT_HILFE):
        wp.richtig += 1
    else:
        wp.falsch += 1

    # Countdown aller anderen geplanten Wiederholungen um 1 verringern.
    for wid in list(session.wiederholungen):
        if wid != task.word_id:
            session.wiederholungen[wid] -= 1

    # Regel 2: Fehler -> Wiederholung einplanen; sonst ggf. aus der Liste nehmen.
    if feedback.ergebnis in (Ergebnis.FALSCH, Ergebnis.UNBEKANNT):
        session.wiederholungen[task.word_id] = WIEDERHOLUNG_ABSTAND
    else:
        session.wiederholungen.pop(task.word_id, None)

    session.erledigt += 1
    session.gezeigt.append(task.word_id)
    session.ergebnisse.append((task.word_id, feedback.ergebnis))

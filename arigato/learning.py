"""Lern- und Auswertungslogik – das „Gehirn“ der App.

Hier stehen alle Lernregeln. Das Modul benutzt KEIN Streamlit, damit wir
jede Regel mit pytest prüfen können, ohne die Oberfläche zu starten (CQ-02).

Die drei zentralen Regeln (bitte so auch im Bericht dokumentieren):

1. Lesehilfen-Regel (Schwerpunkt Gruppe 2)
   Jedes Wort hat eine Hilfestufe von 0 bis 4:
     0 = Volle Hilfe:      Furigana über Kanji + Romaji-Zeile
     1 = Furigana:         nur Furigana (bei Kana-Wörtern: Romaji klein über dem Wort)
     2 = Auf Abruf:        nichts sichtbar, Knopf „Lesehilfe zeigen“
     3 = Ohne Hilfe:       keine Lesehilfe mehr (Wort gilt als sicher)
     4 = Selbst eingeben:  FINALE STUFE – keine Antwortvorschläge mehr,
                           die Bedeutung wird selbst eingetippt
   - Richtig OHNE Hilfe                -> eine Stufe höher (weniger Hilfe)
   - Richtig MIT abgerufener Hilfe     -> Stufe bleibt
     („Hilfe“ = Knopf „Lesehilfe zeigen“ ODER Knopf „Eselsbrücke“)
   - Falsch oder „Weiß ich nicht“      -> eine Stufe tiefer (mehr Hilfe)

   Aufgabenarten:
     Lesen, Stufe 0–3 -> Multiple Choice (4 Antworten zur Auswahl)
     Lesen, Stufe 4   -> Eigene Eingabe (Bedeutung tippen, geprüft in eingabe.py)
     Hören            -> Wort wird vorgelesen, man wählt die richtige Schreibweise
     Zeichenblöcke    -> man baut das Wort aus Zeichen zusammen (siehe bloecke.py)
   Alle Aufgabenarten folgen derselben Lesehilfen-Regel. Im Lernpfad wechseln
   sie sich ab (siehe lektion.py).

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

from arigato.bloecke import check_blocks, make_blocks
from arigato.content import Word
from arigato.eingabe import Treffer, hat_inhalt, pruefe_bedeutung

MIN_STUFE = 0
MAX_STUFE = 4
EINGABE_STUFE = 4  # ab dieser Stufe wird getippt statt angekreuzt
WIEDERHOLUNG_ABSTAND = 2  # nach wie vielen Aufgaben ein Fehler wiederkommt
ANZAHL_OPTIONEN = 4  # 1 richtige + 3 falsche Antworten

STUFEN_NAMEN = {
    0: "Volle Hilfe",
    1: "Furigana",
    2: "Auf Abruf",
    3: "Ohne Hilfe",
    4: "Selbst eingeben",
}

# Die Aufgabenarten für Wörter.
ART_AUSWAHL = "auswahl"  # Lesen: Bedeutung auswählen (Multiple Choice)
ART_EINGABE = "eingabe"  # Lesen: Bedeutung selbst eintippen (Stufe 4)
ART_HOEREN = "hoeren"  # Hören: welches geschriebene Wort wurde vorgelesen?
ART_BLOECKE = "bloecke"  # Zeichenblöcke: Wort aus Zeichen zusammenbauen
ART_LESEN = "lesen"  # Wunsch „Lesen“: je nach Stufe Auswahl oder Eingabe


# ---------------------------------------------------------------------------
# Datenstrukturen
# ---------------------------------------------------------------------------


@dataclass
class WordProgress:
    """Dauerhafter Fortschritt für EIN Wort (wird gespeichert)."""

    stufe: int = MIN_STUFE
    gesehen: int = 0  # 0 = das Wort ist NEU (noch nie geübt)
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
    """Eine einzelne Aufgabe: Was bedeutet das markierte Wort?

    Bei einer Eingabe-Aufgabe (art = "eingabe") gibt es keine Optionen:
    `optionen` ist dann leer und `richtiger_index` ist -1.
    Bei Hören stehen in `optionen` japanische Schreibweisen, bei
    Zeichenblöcken die gemischten Blöcke (dann ist richtiger_index -1).
    """

    word_id: str
    optionen: tuple[str, ...]
    richtiger_index: int
    stufe: int  # Hilfestufe zum Zeitpunkt der Aufgabe
    ist_wiederholung: bool = False
    art: str = ART_AUSWAHL
    ist_neu: bool = False  # True = das Wort wird zum ersten Mal geübt

    @property
    def ist_eingabe(self) -> bool:
        return self.art == ART_EINGABE


class Ergebnis(str, Enum):
    """Mögliche Ergebnisse einer Antwortauswertung."""

    RICHTIG = "richtig"
    RICHTIG_MIT_HILFE = "richtig_mit_hilfe"
    FALSCH = "falsch"
    UNBEKANNT = "unbekannt"  # „Weiß ich nicht“ gedrückt
    LEER = "leer"  # nichts ausgewählt / nichts eingetippt
    UNGUELTIG = "ungueltig"  # Antwort passt zu keiner Option / keine Buchstaben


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
    neue_woerter: list[str] = field(default_factory=list)  # in dieser Sitzung neu gelernt

    @property
    def fertig(self) -> bool:
        return self.erledigt >= self.laenge


# ---------------------------------------------------------------------------
# Regel 1: Lesehilfen
# ---------------------------------------------------------------------------


def aids_for_level(stufe: int) -> ReadingAids:
    """Gibt zurück, welche Lesehilfen bei einer Hilfestufe sichtbar sind.

    Args:
        stufe: Hilfestufe 0–4 (Werte außerhalb werden begrenzt).
    """
    stufe = clamp_stufe(stufe)
    return ReadingAids(
        furigana=stufe <= 1,
        romaji=stufe == 0,
        on_demand=stufe == 2,
    )


def clamp_stufe(stufe: int) -> int:
    """Begrenzt eine Stufe auf den erlaubten Bereich 0–4."""
    return max(MIN_STUFE, min(MAX_STUFE, stufe))


def next_level(stufe: int, ergebnis: Ergebnis) -> int:
    """Berechnet die neue Hilfestufe nach einer Antwort (Lesehilfen-Regel)."""
    if ergebnis == Ergebnis.RICHTIG:
        return clamp_stufe(stufe + 1)
    if ergebnis in (Ergebnis.FALSCH, Ergebnis.UNBEKANNT):
        return clamp_stufe(stufe - 1)
    # RICHTIG_MIT_HILFE, LEER, UNGUELTIG: Stufe bleibt gleich
    return stufe


def task_type_for_level(stufe: int) -> str:
    """Welche Aufgabenart gehört zu einer Stufe? (Stufe 4 = Eingabe)"""
    return ART_EINGABE if clamp_stufe(stufe) >= EINGABE_STUFE else ART_AUSWAHL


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


def make_listening_options(
    word: Word, alle: list[Word], rng: random.Random
) -> tuple[list[str], int]:
    """Optionen für eine Hör-Aufgabe: richtige Schreibweise + 3 andere Wörter.

    Die Ablenker stammen möglichst aus derselben Schrift – sonst könnte man
    die Lösung schon an der Schriftart erkennen.
    """
    gleich = sorted({w.wort for w in alle if w.schrift == word.schrift and w.wort != word.wort})
    andere = sorted({w.wort for w in alle if w.wort != word.wort} - set(gleich))
    gewaehlt = rng.sample(gleich, k=min(ANZAHL_OPTIONEN - 1, len(gleich)))
    if len(gewaehlt) < ANZAHL_OPTIONEN - 1:  # zu wenige in derselben Schrift
        gewaehlt += rng.sample(andere, k=min(ANZAHL_OPTIONEN - 1 - len(gewaehlt), len(andere)))
    optionen = [word.wort, *gewaehlt]
    rng.shuffle(optionen)
    return optionen, optionen.index(word.wort)


def choose_next_task(
    session: Session,
    words: list[Word],
    progress: dict[str, WordProgress],
    rng: random.Random,
    alle_woerter: list[Word] | None = None,
    art: str = ART_LESEN,
) -> Task:
    """Wählt die nächste Aufgabe nach Regel 2 und 3.

    Args:
        session:  aktuelle Sitzung (wird hier NICHT verändert)
        words:    Wörter, aus denen die Aufgabe gewählt wird (z. B. eine Lektion)
        alle_woerter: Wörter für die falschen Antwortoptionen. Standard: `words`.
                  Eine Lektion hat nur 5–6 Wörter – für 4 Optionen brauchen wir mehr.
        progress: gespeicherter Fortschritt je Wort-ID
        rng:      Zufallsgenerator (in Tests mit festem Startwert)
        art:      gewünschte Aufgabenart: "lesen" (Standard), "hoeren" oder "bloecke"

    Raises:
        ValueError: wenn `words` leer ist (z. B. noch keine Wörter freigeschaltet).
                    Die Oberfläche prüft das VORHER und zeigt einen Hinweis.
    """
    if not words:
        raise ValueError("Es gibt noch keine Wörter zum Üben.")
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
        kandidaten = [w for w in words if w.id != letztes] or list(words)

        def sortierschluessel(w: Word) -> tuple[int, int, float]:
            schon_gezeigt = 1 if w.id in session.gezeigt else 0
            stufe = progress.get(w.id, WordProgress()).stufe
            return (schon_gezeigt, stufe, rng.random())

        wort = min(kandidaten, key=sortierschluessel)
        ist_wiederholung = False

    fortschritt = progress.get(wort.id, WordProgress())
    alle = alle_woerter or words
    if art == ART_HOEREN:
        optionen, richtig = make_listening_options(wort, alle, rng)
    elif art == ART_BLOECKE:
        optionen, richtig = list(make_blocks(wort, alle, rng)), -1
    else:
        art = task_type_for_level(fortschritt.stufe)  # Lesen: Auswahl oder Eingabe
        if art == ART_EINGABE:
            optionen, richtig = [], -1  # beim Tippen gibt es keine Vorschläge
        else:
            optionen, richtig = make_options(wort, alle, rng)
    return Task(
        word_id=wort.id,
        optionen=tuple(optionen),
        richtiger_index=richtig,
        stufe=fortschritt.stufe,
        ist_wiederholung=ist_wiederholung,
        art=art,
        ist_neu=fortschritt.gesehen == 0,
    )


# ---------------------------------------------------------------------------
# Auswertung und Feedback
# ---------------------------------------------------------------------------


def classify_answer(
    task: Task, auswahl: int | None, hilfe_genutzt: bool, weiss_nicht: bool = False
) -> Ergebnis:
    """Bestimmt das Ergebnis einer Multiple-Choice-Antwort (GF-03).

    Args:
        task:          die gestellte Aufgabe
        auswahl:       Index der gewählten Option oder None (nichts gewählt)
        hilfe_genutzt: wurde „Lesehilfe zeigen“ oder „Eselsbrücke“ gedrückt?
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


def classify_input(
    word: Word, eingabe: str | None, hilfe_genutzt: bool, weiss_nicht: bool = False
) -> Ergebnis:
    """Bestimmt das Ergebnis einer GETIPPTEN Antwort (Stufe 4).

    Args:
        word:          das abgefragte Wort
        eingabe:       der eingetippte Text (oder None)
        hilfe_genutzt: wurde die Eselsbrücke angesehen?
        weiss_nicht:   wurde „Weiß ich nicht“ gedrückt?
    """
    if weiss_nicht:
        return Ergebnis.UNBEKANNT
    if eingabe is None or not eingabe.strip():
        return Ergebnis.LEER
    if not hat_inhalt(eingabe):
        return Ergebnis.UNGUELTIG  # z. B. nur „???“ oder „123“
    if pruefe_bedeutung(eingabe, word) is None:
        return Ergebnis.FALSCH
    return Ergebnis.RICHTIG_MIT_HILFE if hilfe_genutzt else Ergebnis.RICHTIG


def classify_blocks(
    word: Word, gebaut: str | None, hilfe_genutzt: bool, weiss_nicht: bool = False
) -> Ergebnis:
    """Bestimmt das Ergebnis einer Zeichenblock-Aufgabe.

    Args:
        gebaut: das aus Blöcken zusammengesetzte Wort (oder None/leer)
    """
    if weiss_nicht:
        return Ergebnis.UNBEKANNT
    richtig = check_blocks(word, gebaut)
    if richtig is None:
        return Ergebnis.LEER
    if not richtig:
        return Ergebnis.FALSCH
    return Ergebnis.RICHTIG_MIT_HILFE if hilfe_genutzt else Ergebnis.RICHTIG


def build_feedback(
    task: Task,
    word: Word,
    ergebnis: Ergebnis,
    auswahl: int | None,
    eingabe: str | None = None,
) -> Feedback:
    """Formuliert eine erklärende Rückmeldung (GF-04).

    Args:
        auswahl: gewählte Option (Multiple Choice) – sonst None
        eingabe: getippter Text (Eingabe-Aufgabe) – sonst None
    """
    alt = task.stufe
    neu = next_level(alt, ergebnis)
    loesung = f"**{word.wort}** ({word.lesung}, *{word.romaji}*) heißt **{word.bedeutung}**."
    tipp = f" 💡 {word.merkhilfe}" if word.merkhilfe else ""  # Eselsbrücke ist freiwillig

    if ergebnis == Ergebnis.LEER:
        if task.ist_eingabe:
            hinweis = "Tippe bitte zuerst eine Antwort ein – oder drücke „Weiß ich nicht“."
        elif task.art == ART_BLOECKE:
            hinweis = "Klicke bitte zuerst Zeichenblöcke an – oder drücke „Weiß ich nicht“."
        else:
            hinweis = "Wähle bitte zuerst eine Antwort aus – oder drücke „Weiß ich nicht“."
        return Feedback(ergebnis, "Noch keine Antwort", hinweis, alt, alt, "denkt")
    if ergebnis == Ergebnis.UNGUELTIG:
        hinweis = (
            "Deine Eingabe enthält keine Buchstaben. Tippe die deutsche Bedeutung ein, "
            "zum Beispiel „Haus“."
            if task.ist_eingabe
            else "Diese Antwort gehört nicht zur Aufgabe. Bitte wähle eine der angezeigten "
            "Optionen."
        )
        return Feedback(ergebnis, "Ungültige Antwort", hinweis, alt, alt, "denkt")

    if ergebnis == Ergebnis.RICHTIG:
        titel = "Richtig! すごい！"
        if task.ist_eingabe:
            text = f"{loesung} Du hast die Bedeutung ganz allein eingetippt."
            if eingabe and pruefe_bedeutung(eingabe, word) == Treffer.TIPPFEHLER:
                text += f" (Kleiner Tippfehler – richtig geschrieben: „{word.bedeutung}“.)"
        elif task.art == ART_HOEREN:
            text = f"{loesung} Du hast das Wort am Klang erkannt."
        elif task.art == ART_BLOECKE:
            text = f"{loesung} Du hast das Wort richtig zusammengebaut."
        else:
            text = f"{loesung} Du hast es ohne Lesehilfe und ohne Eselsbrücke geschafft."
        stimmung = "froh"
    elif ergebnis == Ergebnis.RICHTIG_MIT_HILFE:
        titel = "Richtig – mit Hilfe"
        text = (
            f"{loesung} Du hast eine Hilfe benutzt (Lesehilfe oder Eselsbrücke), "
            "deshalb bleibt die Hilfestufe gleich. Versuch es beim nächsten Mal ohne!"
        )
        stimmung = "froh"
    elif ergebnis == Ergebnis.UNBEKANNT:
        titel = "Kein Problem – jetzt weißt du es!"
        text = f"{loesung}{tipp}"
        stimmung = "denkt"
    else:  # FALSCH
        if task.art == ART_BLOECKE:
            gewaehlt = (eingabe or "").strip()
            was = "gebaut"
        elif eingabe is not None:
            gewaehlt = eingabe.strip()
            was = "eingetippt"
        else:
            gewaehlt = task.optionen[auswahl] if auswahl is not None else "?"
            was = "gewählt"
        titel = "Leider nicht ganz"
        text = f"Du hast „{gewaehlt}“ {was}. {loesung}{tipp}"
        stimmung = "traurig"

    if neu < alt:
        text += " Du bekommst bei diesem Wort wieder etwas mehr Lesehilfe."
    elif neu > alt:
        if neu == EINGABE_STUFE:
            text += (
                f" Neue Hilfestufe: {STUFEN_NAMEN[neu]} – beim nächsten Mal tippst du "
                "die Bedeutung selbst ein!"
            )
        else:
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
    if wp.gesehen == 0:
        session.neue_woerter.append(task.word_id)  # für die Auswertung am Ende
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

"""Gesamtstatistik und Lernstreak.

Lernstreak-Regel (bitte so im Bericht dokumentieren):
    - Ein LERNTAG ist ein Kalendertag, an dem mindestens eine Aufgabe
      beantwortet wurde (Leseübung, Karteikarte, Memory oder Hiragana-Übung).
    - Der Streak zählt, wie viele Lerntage DIREKT hintereinander liegen.
    - Wer heute noch nicht gelernt hat, verliert den Streak noch nicht:
      Der Streak von gestern gilt bis Mitternacht weiter. Erst wenn ein
      ganzer Tag ausfällt, beginnt der Streak wieder bei 0.

Alle Werte werden aus dem gespeicherten Fortschritt BERECHNET, nicht extra
gespeichert. So kann die Statistik nie im Widerspruch zum Fortschritt stehen.

Das Modul benutzt kein Streamlit und ist daher direkt testbar. Das Datum
„heute“ wird immer als Parameter übergeben – so können Tests jeden Tag
simulieren, ohne auf die echte Uhr angewiesen zu sein.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta

from arigato.content import SCHRIFT_REIHENFOLGE, Word
from arigato.learning import MAX_STUFE, WordProgress
from arigato.path import FREISCHALT_STUFE

EIN_TAG = timedelta(days=1)


# ---------------------------------------------------------------------------
# Lernstreak
# ---------------------------------------------------------------------------


def _als_daten(lerntage: set[str] | list[str]) -> set[date]:
    """Wandelt gespeicherte Texte wie "2026-11-26" in Datumswerte um.

    Ungültige Einträge werden übersprungen statt einen Absturz auszulösen.
    """
    ergebnis = set()
    for text in lerntage:
        try:
            ergebnis.add(date.fromisoformat(text))
        except (TypeError, ValueError):
            continue
    return ergebnis


def notiere_lerntag(lerntage: set[str], heute: date) -> bool:
    """Trägt `heute` als Lerntag ein.

    Returns:
        True, wenn heute der ERSTE Lerntag ist (dann wächst der Streak gerade).
    """
    text = heute.isoformat()
    if text in lerntage:
        return False
    lerntage.add(text)
    return True


def aktueller_streak(lerntage: set[str] | list[str], heute: date) -> int:
    """Wie viele Tage in Folge wurde gelernt (bis heute bzw. gestern)?"""
    tage = _als_daten(lerntage)
    # Heute noch nicht gelernt? Dann zählen wir ab gestern (Streak lebt noch).
    tag = heute if heute in tage else heute - EIN_TAG
    anzahl = 0
    while tag in tage:
        anzahl += 1
        tag -= EIN_TAG
    return anzahl


def laengster_streak(lerntage: set[str] | list[str]) -> int:
    """Der längste Streak, der jemals erreicht wurde."""
    tage = sorted(_als_daten(lerntage))
    bester = aktuell = 0
    vorheriger: date | None = None
    for tag in tage:
        aktuell = aktuell + 1 if vorheriger is not None and tag - vorheriger == EIN_TAG else 1
        bester = max(bester, aktuell)
        vorheriger = tag
    return bester


def heute_gelernt(lerntage: set[str] | list[str], heute: date) -> bool:
    return heute.isoformat() in set(lerntage)


# ---------------------------------------------------------------------------
# Aligatos Laune (hängt am Lernstreak)
#
# Aligato stirbt nicht – aber es geht ihm schlecht, wenn man nicht lernt:
#   noch nie gelernt     -> "hallo"     (wartet auf den ersten Lerntag)
#   heute gelernt        -> "froh"
#   gestern zuletzt      -> "wartet"    (Streak lebt noch, aber er wird ungeduldig)
#   2–3 Tage nichts      -> "krank"     (liegt mit Fieber im Bett, Streak ist weg)
#   4 und mehr Tage      -> "abgereist" (beleidigt allein nach Japan geflogen!)
# Sobald man wieder lernt, ist er sofort wieder froh.
# ---------------------------------------------------------------------------

LAUNE_TEXTE = {
    "hallo": ("Hallo, ich bin Aligato!", "Lerne heute deine erste Aufgabe, dann starten wir."),
    "froh": ("Aligato ist glücklich!", "Du hast heute gelernt. ありがとう!"),
    "wartet": (
        "Aligato wartet auf dich …",
        "Er schaut ständig zur Tür. Lerne heute, sonst wird er krank!",
    ),
    "krank": (
        "Aligato ist krank! 🤒",
        "Er liegt mit Fieber und Wärmflasche im Bett. Nur eine Lernrunde kann ihn heilen.",
    ),
    "abgereist": (
        "Aligato ist abgereist! ✈️",
        "Auf dem Zettel steht: „Bin beleidigt allein nach Japan geflogen. Lern was, "
        "dann komm ich zurück!“",
    ),
}


def tage_ohne_lernen(lerntage: set[str] | list[str], heute: date) -> int | None:
    """Wie viele Tage ist der letzte Lerntag her? (0 = heute, None = noch nie)"""
    tage = [t for t in _als_daten(lerntage) if t <= heute]
    if not tage:
        return None
    return (heute - max(tage)).days


def aligato_laune(lerntage: set[str] | list[str], heute: date) -> str:
    """Aligatos Laune: "hallo", "froh", "wartet", "krank" oder "abgereist"."""
    tage = tage_ohne_lernen(lerntage, heute)
    if tage is None:
        return "hallo"
    if tage == 0:
        return "froh"
    if tage == 1:
        return "wartet"
    if tage <= 3:
        return "krank"
    return "abgereist"


# ---------------------------------------------------------------------------
# Gesamtstatistik
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SchriftStatistik:
    """Fortschritt in EINER Schrift (eine Zeile der Tabelle)."""

    schrift: str
    gesamt: int
    begonnen: int  # mindestens einmal geübt
    sicher: int  # mindestens Stufe FREISCHALT_STUFE
    gemeistert: int  # höchste Stufe erreicht


@dataclass(frozen=True)
class Gesamtstatistik:
    """Alle Zahlen für die Statistik-Seite."""

    woerter_gesamt: int
    begonnen: int
    sicher: int
    gemeistert: int
    richtig: int  # richtige Antworten in der Leseübung (insgesamt)
    falsch: int
    stufen: dict[int, int]  # Hilfestufe -> Anzahl begonnener Wörter
    pro_schrift: list[SchriftStatistik]
    schwierigste: list[tuple[str, int]]  # (Wort-ID, Anzahl Fehler), meiste zuerst

    @property
    def antworten(self) -> int:
        return self.richtig + self.falsch

    @property
    def trefferquote(self) -> float:
        """Anteil richtiger Antworten zwischen 0.0 und 1.0 (0.0, wenn noch nichts geübt)."""
        return self.richtig / self.antworten if self.antworten else 0.0


def berechne_statistik(
    words: list[Word] | tuple[Word, ...], fortschritt: dict[str, WordProgress]
) -> Gesamtstatistik:
    """Fasst den Fortschritt der Leseübung über ALLE Wörter zusammen."""

    def wp(w: Word) -> WordProgress:
        return fortschritt.get(w.id, WordProgress())

    begonnen = [w for w in words if wp(w).gesehen > 0]

    pro_schrift = []
    for schrift in SCHRIFT_REIHENFOLGE:
        in_schrift = [w for w in words if w.schrift == schrift]
        if not in_schrift:
            continue
        pro_schrift.append(
            SchriftStatistik(
                schrift=schrift,
                gesamt=len(in_schrift),
                begonnen=sum(1 for w in in_schrift if wp(w).gesehen > 0),
                sicher=sum(1 for w in in_schrift if wp(w).stufe >= FREISCHALT_STUFE),
                gemeistert=sum(1 for w in in_schrift if wp(w).stufe == MAX_STUFE),
            )
        )

    stufen = {stufe: 0 for stufe in range(MAX_STUFE + 1)}
    for w in begonnen:
        stufen[wp(w).stufe] += 1

    fehler = sorted(
        ((w.id, wp(w).falsch) for w in words if wp(w).falsch > 0),
        key=lambda paar: paar[1],
        reverse=True,
    )

    return Gesamtstatistik(
        woerter_gesamt=len(words),
        begonnen=len(begonnen),
        sicher=sum(1 for w in words if wp(w).stufe >= FREISCHALT_STUFE),
        gemeistert=sum(1 for w in words if wp(w).stufe == MAX_STUFE),
        richtig=sum(wp(w).richtig for w in words),
        falsch=sum(wp(w).falsch for w in words),
        stufen=stufen,
        pro_schrift=pro_schrift,
        schwierigste=fehler[:5],
    )


def aktivitaet(versuche: list[dict], heute: date, tage: int = 14) -> list[tuple[str, int]]:
    """Wie viele Antworten gab es an jedem Tag – höchstens für die letzten `tage` Tage?

    Die Liste beginnt am ERSTEN Tag mit Antworten (nicht früher). Wer die App
    heute zum ersten Mal benutzt, sieht also nur heute – keine leeren Tage davor.
    Tage zwischendrin ohne Antworten erscheinen mit 0, damit Lücken sichtbar sind.

    Returns:
        Liste aus (Datum als Text "JJJJ-MM-TT", Anzahl), ältester Tag zuerst.
        Leere Liste, wenn es noch keine Antworten gibt.
    """
    # "zeit" sieht so aus: "2026-11-26T14:03:11" – die ersten 10 Zeichen sind das Datum.
    zaehler = Counter(str(v.get("zeit", ""))[:10] for v in versuche)
    tage_mit_antworten = _als_daten(set(zaehler))
    if not tage_mit_antworten:
        return []
    erster = max(min(tage_mit_antworten), heute - timedelta(days=tage - 1))
    ergebnis = []
    tag = erster
    while tag <= heute:
        ergebnis.append((tag.isoformat(), zaehler.get(tag.isoformat(), 0)))
        tag += EIN_TAG
    return ergebnis

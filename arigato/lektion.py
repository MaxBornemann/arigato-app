"""Ablauf einer Wort-Lektion: abwechselnde Aufgaben, Memory und Dialog.

Regeln (bitte so im Bericht dokumentieren):
    - Eine Lektion besteht aus SCHRITTEN. Die Wort-Aufgaben wechseln sich nach
      einem festen Muster ab: Lesen, Lesen, Hören, Lesen, Zeichenblöcke, …
      (Lesen kommt am häufigsten, weil Lesen das Hauptziel der App ist.)
    - In der Mitte der Lektion gibt es eine Runde MEMORY mit den Wörtern der
      Lektion (Wort ↔ Bedeutung).
    - Am Ende steht ein DIALOG: ein kurzes Alltagsgespräch mit Lücken, in die
      man die Wörter der Lektion einsetzt.
    - Die gemischte Wiederholung (ohne Lektion) hat nur Wort-Aufgaben.
    - Memory und Dialog verändern die Hilfestufen NICHT – sie sind zum Üben
      im Zusammenhang da. Die Hilfestufen ändern nur die Wort-Aufgaben.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from arigato.content import Dialog, Word
from arigato.learning import ART_BLOECKE, ART_HOEREN, ART_LESEN

SCHRITT_MEMORY = "memory"
SCHRITT_DIALOG = "dialog"
WORT_SCHRITTE = (ART_LESEN, ART_HOEREN, ART_BLOECKE)

# Reihenfolge der Wort-Aufgaben (wiederholt sich)
MUSTER = (ART_LESEN, ART_LESEN, ART_HOEREN, ART_LESEN, ART_BLOECKE)
MEMORY_PAARE = 4  # Memory in der Lektion: 4 Paare = 8 Karten
MIN_WOERTER_FUER_MEMORY = 3


def build_plan(anzahl_aufgaben: int, anzahl_woerter: int, mit_dialog: bool) -> list[str]:
    """Erstellt den Ablauf einer Lektion.

    Args:
        anzahl_aufgaben: wie viele Wort-Aufgaben (Lesen, Hören, Blöcke)
        anzahl_woerter:  wie viele Wörter die Lektion hat (für Memory)
        mit_dialog:      gibt es am Ende einen Dialog?

    Returns:
        z. B. ["lesen", "lesen", "hoeren", "memory", "lesen", "bloecke", "lesen", "dialog"]
    """
    aufgaben = [MUSTER[i % len(MUSTER)] for i in range(anzahl_aufgaben)]
    plan = list(aufgaben)
    if anzahl_woerter >= MIN_WOERTER_FUER_MEMORY and anzahl_aufgaben >= 2:
        plan.insert(len(aufgaben) // 2, SCHRITT_MEMORY)
    if mit_dialog:
        plan.append(SCHRITT_DIALOG)
    return plan


def anzahl_wort_aufgaben(plan: list[str]) -> int:
    """Wie viele Schritte des Plans sind Wort-Aufgaben (zählen für die Hilfestufen)?"""
    return sum(1 for s in plan if s in WORT_SCHRITTE)


def memory_paare(woerter: list[Word], rng: random.Random, anzahl: int = MEMORY_PAARE):
    """Paare für das Memory in der Lektion: (Wort-ID, japanisch, deutsch)."""
    auswahl = rng.sample(woerter, k=min(anzahl, len(woerter)))
    return [(w.id, w.wort, w.bedeutung) for w in auswahl]


# ---------------------------------------------------------------------------
# Dialog
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DialogErgebnis:
    """Ergebnis eines Dialogs: welche Lücke richtig oder falsch war."""

    richtig: tuple[bool, ...]  # je Lücke (in Reihenfolge)
    gewaehlt: tuple[str | None, ...]  # gewählte Wort-ID je Lücke

    @property
    def anzahl_richtig(self) -> int:
        return sum(self.richtig)

    @property
    def anzahl(self) -> int:
        return len(self.richtig)


def dialog_optionen(dialog: Dialog, woerter: list[Word], rng: random.Random) -> list[str]:
    """Wort-IDs, die für die Lücken zur Auswahl stehen (alle Wörter der Lektion, gemischt)."""
    ids = [w.id for w in woerter]
    for wid in dialog.luecken:  # Sicherheit: jede Lösung muss wählbar sein
        if wid not in ids:
            ids.append(wid)
    rng.shuffle(ids)
    return ids


def check_dialog(dialog: Dialog, antworten: list[str | None]) -> DialogErgebnis:
    """Vergleicht die gewählten Wörter mit den Lücken des Dialogs.

    Args:
        antworten: gewählte Wort-ID je Lücke (None = nichts gewählt)
    """
    loesungen = dialog.luecken
    gewaehlt = list(antworten) + [None] * (len(loesungen) - len(antworten))
    richtig = tuple(g == loesung for g, loesung in zip(gewaehlt, loesungen, strict=False))
    return DialogErgebnis(richtig=richtig, gewaehlt=tuple(gewaehlt[: len(loesungen)]))

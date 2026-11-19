"""Karteikarten zum schnellen Auswendiglernen (Lernkartei nach Leitner).

Idee der Lernkartei: Jede Karte liegt in einem von 3 Fächern.
    Fach 1 = neu oder oft vergessen  -> kommt am häufigsten dran
    Fach 2 = schon ein paar Mal gewusst
    Fach 3 = sitzt                   -> kommt am seltensten dran

Regeln (bitte so im Bericht dokumentieren):
    - „Gewusst“       -> Karte rückt ein Fach weiter (höchstens Fach 3)
    - „Nicht gewusst“ -> Karte fällt zurück in Fach 1
    - Nächste Karte: eine Karte aus dem niedrigsten Fach, das belegt ist.
      Innerhalb des Fachs wird zufällig gewählt, aber nie dieselbe Karte
      zweimal direkt hintereinander.

WICHTIG – Grenze dieses Modus:
    Bei Karteikarten bewertet sich die Person SELBST („gewusst“ oder
    „nicht gewusst“). Die App kann das nicht überprüfen. Deshalb wirken
    Karteikarten NICHT auf die Hilfestufen der Leseübung. Dort zählen nur
    überprüfte Antworten. Beide Fortschritte werden getrennt gespeichert.
"""

from __future__ import annotations

import random

ANZAHL_FAECHER = 3
START_FACH = 1


def box_of(faecher: dict[str, int], word_id: str) -> int:
    """Gibt das Fach einer Karte zurück (neue Karten liegen in Fach 1)."""
    return faecher.get(word_id, START_FACH)


def rate_card(faecher: dict[str, int], word_id: str, gewusst: bool) -> int:
    """Verschiebt eine Karte nach der Selbstbewertung.

    Args:
        faecher: Fach je Wort-ID (wird direkt verändert)
        word_id: die bewertete Karte
        gewusst: True = „Gewusst“, False = „Nicht gewusst“

    Returns:
        Das neue Fach der Karte.
    """
    neu = min(ANZAHL_FAECHER, box_of(faecher, word_id) + 1) if gewusst else START_FACH
    faecher[word_id] = neu
    return neu


def next_card(
    faecher: dict[str, int],
    word_ids: list[str],
    letzte: str | None,
    rng: random.Random,
) -> str:
    """Wählt die nächste Karte aus dem niedrigsten belegten Fach.

    Args:
        faecher:  Fach je Wort-ID
        word_ids: Karten, die gerade im Stapel sind (z. B. freigeschaltete Wörter)
        letzte:   zuletzt gezeigte Karte (soll nicht sofort wiederkommen)
        rng:      Zufallsgenerator (in Tests mit festem Startwert)

    Raises:
        ValueError: wenn der Stapel leer ist.
    """
    if not word_ids:
        raise ValueError("Der Kartenstapel ist leer.")
    # Bei nur einer Karte geht es nicht anders, als sie zu wiederholen.
    kandidaten = [w for w in word_ids if w != letzte] or list(word_ids)
    niedrigstes = min(box_of(faecher, w) for w in kandidaten)
    im_fach = [w for w in kandidaten if box_of(faecher, w) == niedrigstes]
    return rng.choice(im_fach)


def box_counts(faecher: dict[str, int], word_ids: list[str]) -> dict[int, int]:
    """Zählt, wie viele Karten in jedem Fach liegen: {1: 5, 2: 3, 3: 1}."""
    zaehler = {fach: 0 for fach in range(1, ANZAHL_FAECHER + 1)}
    for wid in word_ids:
        zaehler[box_of(faecher, wid)] += 1
    return zaehler

"""Lexikon: Theorie zum Nachschlagen (das „Fragenfeld“ der App).

Die Texte stehen in data/lexikon.json. Man tippt eine Frage oder ein
Stichwort ein (z. B. „Wann benutze ich Katakana?“ oder „は wa“), und die App
zeigt die passendsten Einträge.

So funktioniert die Suche (bitte so im Bericht dokumentieren):
    1. Die Frage wird in einzelne Suchwörter zerlegt. Kurze Füllwörter
       („wie“, „ich“, „die“ …) werden ignoriert.
    2. Für jeden Eintrag werden Punkte vergeben:
         Treffer im Titel      = 5 Punkte
         Treffer in Stichwort  = 3 Punkte
         Treffer im Text       = 1 Punkt
    3. Die Einträge mit den meisten Punkten kommen zuerst.

Es gibt bewusst KEINE KI: Die Suche läuft offline, kostet nichts und gibt
nur geprüfte Texte zurück.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

from arigato.content import ContentError

# Wörter, die in fast jeder Frage vorkommen und nichts über das Thema sagen.
FUELLWOERTER = {
    "was", "wie", "wann", "wo", "warum", "welche", "welcher", "welches", "ist", "sind",
    "ich", "man", "die", "der", "das", "den", "dem", "ein", "eine", "einen", "und", "oder",
    "mit", "für", "von", "zu", "im", "in", "auf", "bei", "es", "gibt", "kann", "benutze",
    "heißt", "bedeutet", "funktioniert", "schreibt", "mir", "mich", "wir", "du",
}  # fmt: skip

PUNKTE_TITEL = 5
PUNKTE_STICHWORT = 3
PUNKTE_TEXT = 1


@dataclass(frozen=True)
class LexikonEintrag:
    id: str
    titel: str
    gruppe: str  # z. B. "Schriften", "Zeichen", "Grammatik", "Alltag", "App"
    stichworte: tuple[str, ...]
    text: str  # Markdown


def load_lexikon(pfad: Path) -> tuple[LexikonEintrag, ...]:
    """Lädt das Lexikon.

    Raises:
        ContentError: Datei fehlt, ist kein gültiges JSON oder ein Eintrag ist unvollständig.
    """
    if not pfad.exists():
        raise ContentError(f"Die Lexikon-Datei wurde nicht gefunden: {pfad}")
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ContentError(f"Die Lexikon-Datei ist kein gültiges JSON: {err}") from err
    eintraege = []
    for i, e in enumerate(daten.get("eintraege", [])):
        for feld in ("id", "titel", "text"):
            if not e.get(feld):
                raise ContentError(f"Lexikon-Eintrag Nr. {i + 1}: '{feld}' fehlt.")
        eintraege.append(
            LexikonEintrag(
                id=e["id"],
                titel=e["titel"],
                gruppe=e.get("gruppe", "Allgemein"),
                stichworte=tuple(e.get("stichworte", [])),
                text=e["text"],
            )
        )
    return tuple(eintraege)


def suchwoerter(frage: str) -> list[str]:
    """Zerlegt eine Frage in Suchwörter (klein geschrieben, ohne Füllwörter).

    Japanische Zeichen bleiben erhalten: „は wa“ -> ["は", "wa"].
    """
    woerter = re.findall(r"[\w゛゜ー]+", frage.lower())
    return [w for w in woerter if w not in FUELLWOERTER and (len(w) > 1 or not w.isascii())]


def punkte(eintrag: LexikonEintrag, woerter: list[str]) -> int:
    """Wie gut passt ein Eintrag zu den Suchwörtern?"""
    titel = eintrag.titel.lower()
    stichworte = [s.lower() for s in eintrag.stichworte]
    text = eintrag.text.lower()
    summe = 0
    for wort in woerter:
        if wort in titel:
            summe += PUNKTE_TITEL
        if any(wort in s for s in stichworte):
            summe += PUNKTE_STICHWORT
        if wort in text:
            summe += PUNKTE_TEXT
    return summe


def suche(
    eintraege: tuple[LexikonEintrag, ...] | list[LexikonEintrag], frage: str, max_treffer: int = 5
) -> list[LexikonEintrag]:
    """Gibt die passendsten Einträge zu einer Frage zurück (beste zuerst)."""
    woerter = suchwoerter(frage)
    if not woerter:
        return []
    bewertet = [(punkte(e, woerter), i, e) for i, e in enumerate(eintraege)]
    treffer = [b for b in bewertet if b[0] > 0]
    treffer.sort(key=lambda b: (-b[0], b[1]))  # meiste Punkte zuerst, sonst Dateireihenfolge
    return [e for _, _, e in treffer[:max_treffer]]

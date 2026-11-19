"""Dauerhafte Speicherung des Lernfortschritts (GF-06, CQ-04).

Wir speichern in einer einfachen JSON-Datei. Vorteil: Man kann sie mit
jedem Texteditor öffnen und im Bericht leicht erklären. Für eine App mit
vielen Nutzer*innen wäre später eine Datenbank (z. B. SQLite) sinnvoller.

Aufbau der Datei:
    {
      "version": 1,
      "fortschritt": {"mizu": {"stufe": 1, "gesehen": 3, "richtig": 2, "falsch": 1}},
      "versuche": [{"zeit": "...", "wort": "mizu", "ergebnis": "richtig", "stufe": 1}],
      "karteikarten": {"mizu": 2}
    }

"fortschritt" (Leseübung, von der App geprüft) und "karteikarten" (Fach je
Karte, Selbstbewertung) sind absichtlich getrennt – siehe flashcards.py.
Dateien der Version 1 (ohne "karteikarten") lassen sich weiter laden.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from arigato.flashcards import ANZAHL_FAECHER
from arigato.learning import WordProgress, clamp_stufe

DATEI_VERSION = 2


@dataclass
class SavedData:
    """Alles, was zwischen zwei App-Starts erhalten bleibt."""

    fortschritt: dict[str, WordProgress] = field(default_factory=dict)
    versuche: list[dict] = field(default_factory=list)
    karteikarten: dict[str, int] = field(default_factory=dict)  # Wort-ID -> Fach 1–3
    warnung: str | None = None  # Hinweis für die Oberfläche, falls etwas schiefging


def load_progress(path: Path) -> SavedData:
    """Lädt den gespeicherten Fortschritt.

    Fehlt die Datei, starten wir einfach leer. Ist sie kaputt, wird sie
    als *.kaputt.json gesichert (nichts geht verloren) und wir starten leer
    – mit einer verständlichen Warnung (GF-07).
    """
    if not path.exists():
        return SavedData()

    try:
        roh = json.loads(path.read_text(encoding="utf-8"))
        fortschritt = {
            wid: WordProgress(
                stufe=clamp_stufe(int(wp.get("stufe", 0))),
                gesehen=int(wp.get("gesehen", 0)),
                richtig=int(wp.get("richtig", 0)),
                falsch=int(wp.get("falsch", 0)),
            )
            for wid, wp in roh.get("fortschritt", {}).items()
        }
        versuche = list(roh.get("versuche", []))
        karteikarten = {
            wid: max(1, min(ANZAHL_FAECHER, int(fach)))
            for wid, fach in roh.get("karteikarten", {}).items()
        }
        return SavedData(fortschritt=fortschritt, versuche=versuche, karteikarten=karteikarten)
    except (json.JSONDecodeError, AttributeError, TypeError, ValueError):
        sicherung = path.with_suffix(".kaputt.json")
        path.replace(sicherung)
        return SavedData(
            warnung=(
                "Die Fortschrittsdatei war beschädigt und wurde als "
                f"„{sicherung.name}“ gesichert. Du startest mit neuem Fortschritt."
            )
        )


def save_progress(path: Path, data: SavedData) -> None:
    """Schreibt den Fortschritt auf die Festplatte.

    Wir schreiben erst in eine Hilfsdatei und benennen sie dann um. So
    entsteht keine halbe Datei, falls das Programm mittendrin abbricht.

    Raises:
        OSError: wenn nicht gespeichert werden kann (z. B. keine Schreibrechte).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    inhalt = {
        "version": DATEI_VERSION,
        "fortschritt": {wid: asdict(wp) for wid, wp in data.fortschritt.items()},
        "versuche": data.versuche,
        "karteikarten": data.karteikarten,
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(inhalt, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def log_attempt(data: SavedData, word_id: str, ergebnis: str, stufe: int) -> None:
    """Hängt einen Versuch an das Protokoll an (für Sitzungsübersicht und Bericht)."""
    data.versuche.append(
        {
            "zeit": datetime.now().isoformat(timespec="seconds"),
            "wort": word_id,
            "ergebnis": ergebnis,
            "stufe": stufe,
        }
    )


def reset_progress(path: Path) -> None:
    """Löscht den gespeicherten Fortschritt (Knopf „Fortschritt zurücksetzen“)."""
    if path.exists():
        path.unlink()

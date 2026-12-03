"""Dauerhafte Speicherung des Lernfortschritts (GF-06, CQ-04).

Wir speichern in einer einfachen JSON-Datei. Vorteil: Man kann sie mit
jedem Texteditor öffnen und im Bericht leicht erklären. Für eine App mit
vielen Nutzer*innen wäre später eine Datenbank (z. B. SQLite) sinnvoller.

Aufbau der Datei (Version 4):
    {
      "version": 4,
      "fortschritt": {"mizu": {"stufe": 1, "gesehen": 3, "richtig": 2, "falsch": 1}},
      "versuche": [{"zeit": "...", "art": "lesen", "wort": "mizu",
                    "ergebnis": "richtig", "stufe": 1}],
      "karteikarten": {"mizu": 2},
      "zeichen": {"あ": 3, "カ": 1, "駅": 2},
      "zeichen_reihen": {"hiragana": ["a", "ka"]},
      "tests": ["h-t1"],
      "lerntage": ["2026-11-25", "2026-11-26"],
      "einfuehrung_gesehen": true
    }

Bedeutung der Teile:
    fortschritt         – Hilfestufe je Wort (Leseübung, von der App geprüft)
    versuche            – Protokoll aller Antworten (für Statistik und Bericht);
                          "art" ist "lesen", "karte", "zeichen", "dialog" oder "test"
    karteikarten        – Fach 1–3 je Wort-Karte (getrennt von der Hilfestufe!)
    zeichen             – Fach 1–3 je Schriftzeichen (Hiragana, Katakana, Kanji)
    zeichen_reihen      – selbst gewählte Reihen beim freien Üben (fehlt ein
                          Zeichensatz, kommen die Reihen automatisch dazu)
    tests               – IDs der bestandenen Tests im Lernpfad
    lerntage            – an welchen Tagen gelernt wurde (für den Lernstreak)
    einfuehrung_gesehen – wurde die Einführung beim ersten Start schon gezeigt?

Ältere Dateien (Version 1–3) lassen sich weiter laden: Fehlende Teile werden
mit sinnvollen Startwerten ergänzt, umbenannte Teile werden übernommen.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from arigato.flashcards import ANZAHL_FAECHER
from arigato.learning import WordProgress, clamp_stufe

DATEI_VERSION = 4
MAX_VERSUCHE = 3000  # ältere Einträge im Protokoll werden beim Speichern weggelassen


@dataclass
class SavedData:
    """Alles, was zwischen zwei App-Starts erhalten bleibt."""

    fortschritt: dict[str, WordProgress] = field(default_factory=dict)
    versuche: list[dict] = field(default_factory=list)
    karteikarten: dict[str, int] = field(default_factory=dict)  # Wort-ID -> Fach 1–3
    zeichen: dict[str, int] = field(default_factory=dict)  # Schriftzeichen -> Fach 1–3
    zeichen_reihen: dict[str, list[str]] = field(default_factory=dict)  # Satz -> Reihen
    tests: set[str] = field(default_factory=set)  # bestandene Tests
    lerntage: set[str] = field(default_factory=set)  # z. B. {"2026-11-26"}
    einfuehrung_gesehen: bool = False
    warnung: str | None = None  # Hinweis für die Oberfläche, falls etwas schiefging


def _faecher_laden(roh: dict) -> dict[str, int]:
    """Liest Fächer (1–3) und begrenzt unsinnige Werte auf den erlaubten Bereich."""
    return {schluessel: max(1, min(ANZAHL_FAECHER, int(fach))) for schluessel, fach in roh.items()}


def _lerntage_aus_versuchen(versuche: list[dict]) -> set[str]:
    """Für alte Dateien ohne "lerntage": Lerntage aus dem Protokoll ablesen."""
    return {str(v["zeit"])[:10] for v in versuche if isinstance(v, dict) and v.get("zeit")}


def daten_aus_dict(roh: dict) -> SavedData:
    """Baut aus einem gespeicherten Datenpaket (dict) wieder ein SavedData.

    Fehlende Teile werden mit Startwerten ergänzt, unsinnige Werte begrenzt.

    Raises:
        AttributeError, TypeError, ValueError, KeyError: wenn das Paket kaputt ist.
    """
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

    if "lerntage" in roh:
        lerntage = {str(t) for t in roh["lerntage"]}
    else:
        lerntage = _lerntage_aus_versuchen(versuche)

    # Version 3 hieß das Zeichen-Fach noch "hiragana" -> übernehmen.
    zeichen = _faecher_laden(roh.get("zeichen", roh.get("hiragana", {})))

    zeichen_reihen = {
        str(satz): [str(r) for r in reihen]
        for satz, reihen in roh.get("zeichen_reihen", {}).items()
    }

    return SavedData(
        fortschritt=fortschritt,
        versuche=versuche,
        karteikarten=_faecher_laden(roh.get("karteikarten", {})),
        zeichen=zeichen,
        zeichen_reihen=zeichen_reihen,
        tests={str(t) for t in roh.get("tests", [])},
        lerntage=lerntage,
        # Wer schon geübt hat, kennt die App und muss die Einführung nicht sehen.
        einfuehrung_gesehen=bool(roh.get("einfuehrung_gesehen", bool(fortschritt))),
    )


def daten_zu_dict(data: SavedData) -> dict:
    """Wandelt SavedData in ein Datenpaket (dict) um, das man als JSON speichern kann."""
    return {
        "version": DATEI_VERSION,
        "fortschritt": {wid: asdict(wp) for wid, wp in data.fortschritt.items()},
        # Nur die neuesten Versuche – sonst wird das Datenpaket (online!) immer größer.
        "versuche": data.versuche[-MAX_VERSUCHE:],
        "karteikarten": data.karteikarten,
        "zeichen": data.zeichen,
        "zeichen_reihen": data.zeichen_reihen,
        "tests": sorted(data.tests),  # Mengen kennt JSON nicht -> sortierte Liste
        "lerntage": sorted(data.lerntage),
        "einfuehrung_gesehen": data.einfuehrung_gesehen,
    }


def load_progress(path: Path) -> SavedData:
    """Lädt den gespeicherten Fortschritt aus einer Datei.

    Fehlt die Datei, starten wir einfach leer. Ist sie kaputt, wird sie
    als *.kaputt.json gesichert (nichts geht verloren) und wir starten leer
    – mit einer verständlichen Warnung (GF-07).
    """
    if not path.exists():
        return SavedData()
    try:
        return daten_aus_dict(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, AttributeError, TypeError, ValueError, KeyError):
        sicherung = path.with_suffix(".kaputt.json")
        path.replace(sicherung)
        return SavedData(
            warnung=(
                "Die Fortschrittsdatei war beschädigt und wurde als "
                f"„{sicherung.name}“ gesichert. Du startest mit neuem Fortschritt."
            )
        )


def save_progress(path: Path, data: SavedData) -> None:
    """Schreibt den Fortschritt in eine Datei.

    Wir schreiben erst in eine Hilfsdatei und benennen sie dann um. So
    entsteht keine halbe Datei, falls das Programm mittendrin abbricht.

    Raises:
        OSError: wenn nicht gespeichert werden kann (z. B. keine Schreibrechte).
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(daten_zu_dict(data), ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def log_attempt(
    data: SavedData, word_id: str, ergebnis: str, stufe: int, art: str = "lesen"
) -> None:
    """Hängt einen Versuch an das Protokoll an (für Statistik und Bericht).

    Args:
        word_id:  Wort-ID (bei art="zeichen" das Zeichen selbst, z. B. "あ")
        ergebnis: z. B. "richtig" oder "falsch"
        stufe:    Hilfestufe (Leseübung) bzw. Fach (Karteikarte, Zeichen) danach
        art:      "lesen", "karte", "zeichen", "dialog" oder "test"
    """
    data.versuche.append(
        {
            "zeit": datetime.now().isoformat(timespec="seconds"),
            "art": art,
            "wort": word_id,
            "ergebnis": ergebnis,
            "stufe": stufe,
        }
    )


def reset_progress(path: Path) -> None:
    """Löscht den gespeicherten Fortschritt (Knopf „Fortschritt zurücksetzen“)."""
    if path.exists():
        path.unlink()

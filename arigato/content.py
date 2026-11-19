"""Laden und Prüfen des Inhaltssatzes (Datenzugriff, CQ-04).

Dieses Modul kennt NUR die Datei mit den Lerninhalten. Es weiß nichts
über Streamlit und nichts über den Lernfortschritt. So können wir es
ohne Oberfläche testen.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

# Erlaubte Werte für das Feld "schrift". Damit fällt ein Tippfehler in
# der JSON-Datei sofort auf, statt später in der App zu stören.
SCHRIFTEN = {"Kanji", "Hiragana", "Katakana"}


class ContentError(Exception):
    """Wird ausgelöst, wenn die Inhaltsdatei fehlt oder fehlerhaft ist."""


@dataclass(frozen=True)
class Segment:
    """Ein Stück eines Satzes.

    Attribute:
        text:   Der angezeigte Text, z. B. "水" oder "をください。".
        lesung: Hiragana-Lesung (Furigana) – nur bei Kanji, sonst None.
        ziel:   True, wenn dieses Segment das Zielwort ist.
    """

    text: str
    lesung: str | None = None
    ziel: bool = False


@dataclass(frozen=True)
class Word:
    """Ein Zielwort mit seinem Beispielsatz.

    frozen=True bedeutet: Ein Word kann nach dem Laden nicht mehr
    verändert werden. Lerninhalte bleiben so getrennt vom Fortschritt.
    """

    id: str
    wort: str
    lesung: str
    romaji: str
    bedeutung: str
    schrift: str
    satz: tuple[Segment, ...]
    satz_romaji: str
    satz_deutsch: str
    merkhilfe: str  # Eselsbrücke für das ganze Wort
    # Zerlegung in einzelne Zeichen: (Zeichen, Bedeutung) bei Kanji,
    # (Zeichen, Romaji) bei Kana. Hilft, die Schriftzeichen zu verstehen.
    zeichen: tuple[tuple[str, str], ...] = ()
    geprueft_von: str | None = None

    @property
    def has_kanji(self) -> bool:
        """True, wenn das Wort Kanji enthält (dann ist Furigana sinnvoll)."""
        return self.schrift == "Kanji"


@dataclass(frozen=True)
class Lesson:
    """Eine Lektion im Lernpfad: eine kleine Gruppe von Wörtern."""

    id: str
    titel: str
    symbol: str
    beschreibung: str
    woerter: tuple[str, ...]  # Wort-IDs in dieser Lektion


@dataclass(frozen=True)
class Course:
    """Der gesamte Inhaltssatz: alle Wörter + der Lernpfad."""

    words: tuple[Word, ...]
    lessons: tuple[Lesson, ...]

    def words_of(self, lesson: Lesson) -> list[Word]:
        """Gibt die Wörter einer Lektion in der festgelegten Reihenfolge zurück."""
        nach_id = {w.id: w for w in self.words}
        return [nach_id[wid] for wid in lesson.woerter]


# Pflichtfelder jedes Worteintrags in der JSON-Datei.
_PFLICHTFELDER = (
    "id",
    "wort",
    "lesung",
    "romaji",
    "bedeutung",
    "schrift",
    "satz",
    "satz_romaji",
    "satz_deutsch",
    "merkhilfe",
)


def _parse_word(raw: dict, index: int) -> Word:
    """Wandelt einen JSON-Eintrag in ein Word um und prüft ihn.

    Raises:
        ContentError: Wenn ein Pflichtfeld fehlt oder ungültig ist.
    """
    wo = f"Eintrag Nr. {index + 1}"
    for feld in _PFLICHTFELDER:
        if feld not in raw or raw[feld] in ("", None, []):
            raise ContentError(f"{wo}: Das Feld '{feld}' fehlt oder ist leer.")

    if raw["schrift"] not in SCHRIFTEN:
        raise ContentError(f"{wo} ({raw['id']}): 'schrift' muss eins von {sorted(SCHRIFTEN)} sein.")

    segmente = tuple(
        Segment(
            text=s["text"],
            lesung=s.get("lesung"),
            ziel=bool(s.get("ziel", False)),
        )
        for s in raw["satz"]
    )
    # Genau ein Segment muss das Zielwort sein – sonst wüsste die App nicht,
    # welches Wort sie hervorheben soll.
    ziele = [s for s in segmente if s.ziel]
    if len(ziele) != 1:
        raise ContentError(f"{wo} ({raw['id']}): Der Satz braucht genau ein Zielwort.")
    if ziele[0].text != raw["wort"]:
        raise ContentError(f"{wo} ({raw['id']}): Das Zielwort im Satz passt nicht zum Feld 'wort'.")

    return Word(
        id=raw["id"],
        wort=raw["wort"],
        lesung=raw["lesung"],
        romaji=raw["romaji"],
        bedeutung=raw["bedeutung"],
        schrift=raw["schrift"],
        satz=segmente,
        satz_romaji=raw["satz_romaji"],
        satz_deutsch=raw["satz_deutsch"],
        merkhilfe=raw["merkhilfe"],
        zeichen=_parse_zeichen(raw.get("zeichen", []), wo),
        geprueft_von=raw.get("geprueft_von"),
    )


def _parse_zeichen(raw: list, wo: str) -> tuple[tuple[str, str], ...]:
    """Prüft die Zeichen-Zerlegung: eine Liste aus [Zeichen, Erklärung]-Paaren."""
    if not isinstance(raw, list) or any(
        not isinstance(p, list) or len(p) != 2 or not all(p) for p in raw
    ):
        raise ContentError(f"{wo}: 'zeichen' muss eine Liste aus [Zeichen, Erklärung] sein.")
    return tuple((p[0], p[1]) for p in raw)


def _parse_lessons(raw: list, word_ids: set[str]) -> tuple[Lesson, ...]:
    """Prüft die Lektionen: Jede braucht Wörter, und jedes Wort muss existieren."""
    if not raw:
        raise ContentError("Die Inhaltsdatei braucht mindestens eine Lektion ('lektionen').")
    lessons = []
    for i, lr in enumerate(raw):
        wo = f"Lektion Nr. {i + 1}"
        for feld in ("id", "titel", "woerter"):
            if not lr.get(feld):
                raise ContentError(f"{wo}: Das Feld '{feld}' fehlt oder ist leer.")
        unbekannt = [wid for wid in lr["woerter"] if wid not in word_ids]
        if unbekannt:
            raise ContentError(f"{wo} ({lr['id']}): Unbekannte Wort-IDs {unbekannt}.")
        lessons.append(
            Lesson(
                id=lr["id"],
                titel=lr["titel"],
                symbol=lr.get("symbol", "📘"),
                beschreibung=lr.get("beschreibung", ""),
                woerter=tuple(lr["woerter"]),
            )
        )
    return tuple(lessons)


def load_words(path: Path) -> list[Word]:
    """Kurzform: lädt nur die Wörter (siehe load_course)."""
    return list(load_course(path).words)


def load_course(path: Path) -> Course:
    """Lädt Wörter und Lernpfad aus der JSON-Datei und prüft beides.

    Args:
        path: Pfad zur Inhaltsdatei (z. B. data/inhalte.json).

    Returns:
        Course mit allen Wörtern (Reihenfolge der Datei) und Lektionen.

    Raises:
        ContentError: Datei fehlt, ist kein gültiges JSON, enthält zu wenige
            Wörter, doppelte IDs, fehlerhafte Einträge oder Lektionen.
    """
    if not path.exists():
        raise ContentError(f"Die Inhaltsdatei wurde nicht gefunden: {path}")
    try:
        daten = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ContentError(f"Die Inhaltsdatei ist kein gültiges JSON: {err}") from err

    eintraege = daten.get("woerter", [])
    words = [_parse_word(raw, i) for i, raw in enumerate(eintraege)]

    # Für Multiple Choice brauchen wir 1 richtige + 3 falsche Antworten.
    if len(words) < 4:
        raise ContentError("Es werden mindestens 4 Wörter benötigt.")

    ids = [w.id for w in words]
    doppelt = {i for i in ids if ids.count(i) > 1}
    if doppelt:
        raise ContentError(f"Doppelte IDs in der Inhaltsdatei: {sorted(doppelt)}")

    lessons = _parse_lessons(daten.get("lektionen", []), set(ids))
    return Course(words=tuple(words), lessons=lessons)

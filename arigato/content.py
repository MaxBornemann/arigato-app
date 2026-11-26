"""Laden und Prüfen der Lerninhalte (Datenzugriff, CQ-04).

Dieses Modul kennt NUR die Dateien im Ordner `data/`. Es weiß nichts über
Streamlit und nichts über den Lernfortschritt. So können wir es ohne
Oberfläche testen.

Dateien:
    woerter_*.json  – der Wortschatz (alle Dateien mit diesem Namen werden geladen)
    pfad.json       – der Lernpfad (Kapitel, Stationen, Dialoge) und die Themen

Kurzschreibweise für Sätze (spart viel Tipparbeit in den JSON-Dateien):
    <…>           markiert das Zielwort
    {漢字|よみ}    gibt die Furigana (Lesung) eines Kanji an
    [[wort-id]]   (nur in Dialogen) eine Lücke für das Wort mit dieser ID
    Beispiel: "<{水|みず}>をください。" -> Zielwort 水 mit Lesung みず, danach をください。
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

# Die japanischen Schriften in der Reihenfolge, in der man sie lernt.
# „Kombination“ = ein Wort mischt mehrere Schriften (z. B. 食べる = Kanji + Hiragana).
SCHRIFT_REIHENFOLGE = ("Hiragana", "Katakana", "Kanji", "Kombination")
SCHRIFTEN = set(SCHRIFT_REIHENFOLGE)

# Aufgabenarten einer Station im Lernpfad
STATION_ZEICHEN = "zeichen"  # Schriftzeichen lernen
STATION_TEST = "test"  # Test über die bisher gelernten Zeichen
STATION_WOERTER = "woerter"  # Wort-Lektion
STATIONSTYPEN = {STATION_ZEICHEN, STATION_TEST, STATION_WOERTER}


class ContentError(Exception):
    """Wird ausgelöst, wenn eine Inhaltsdatei fehlt oder fehlerhaft ist."""


# ---------------------------------------------------------------------------
# Datenstrukturen
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Segment:
    """Ein Stück eines Satzes.

    Attribute:
        text:   Der angezeigte Text, z. B. "水" oder "をください。".
        lesung: Hiragana-Lesung (Furigana) – nur bei Kanji, sonst None.
        ziel:   True, wenn dieses Segment zum Zielwort gehört.
        luecke: Wort-ID, wenn hier eine Lücke ist (nur in Dialogen), sonst None.
    """

    text: str
    lesung: str | None = None
    ziel: bool = False
    luecke: str | None = None


@dataclass(frozen=True)
class Word:
    """Ein Wort mit seinem Beispielsatz.

    frozen=True bedeutet: Ein Word kann nach dem Laden nicht mehr verändert
    werden. Lerninhalte bleiben so getrennt vom Fortschritt.
    """

    id: str
    wort: str  # japanische Schreibweise, z. B. "食べる"
    lesung: str  # Lesung in Kana, z. B. "たべる"
    romaji: str
    bedeutung: str
    schrift: str  # automatisch erkannt: Hiragana, Katakana, Kanji oder Kombination
    satz: tuple[Segment, ...]
    satz_romaji: str
    satz_deutsch: str
    merkhilfe: str = ""  # Eselsbrücke (freiwillig)
    alternativen: tuple[str, ...] = ()  # weitere richtige Übersetzungen beim Tippen
    schwierigkeit: int = 1  # 1 = leicht, 2 = mittel, 3 = schwer
    themen: tuple[str, ...] = ()  # z. B. ("restaurant", "einkaufen")
    geprueft_von: str | None = None

    @property
    def has_kanji(self) -> bool:
        """True, wenn das Wort Kanji enthält (dann ist Furigana sinnvoll)."""
        return any(ist_kanji(z) for z in self.wort)

    @property
    def satz_lesung(self) -> str:
        """Der Beispielsatz komplett in Kana – für die Sprachausgabe.

        Kanji werden durch ihre Lesung ersetzt. So liest die Computerstimme
        garantiert richtig vor (bei Kanji rät sie manchmal falsch).
        """
        return "".join(seg.lesung or seg.text for seg in self.satz)


@dataclass(frozen=True)
class DialogZeile:
    """Eine Zeile eines Dialogs: Wer sagt was (mit Lücken) und was heißt das?"""

    wer: str
    segmente: tuple[Segment, ...]
    deutsch: str

    @property
    def luecken(self) -> list[str]:
        """Wort-IDs der Lücken in dieser Zeile (in Reihenfolge)."""
        return [s.luecke for s in self.segmente if s.luecke]


@dataclass(frozen=True)
class Dialog:
    titel: str
    zeilen: tuple[DialogZeile, ...]

    @property
    def luecken(self) -> list[str]:
        """Alle Lücken des Dialogs (Wort-IDs), Zeile für Zeile."""
        return [wid for zeile in self.zeilen for wid in zeile.luecken]


@dataclass(frozen=True)
class Station:
    """Eine Station im Lernpfad (ein Knoten auf dem Weg)."""

    id: str
    typ: str  # "zeichen", "test" oder "woerter"
    titel: str
    symbol: str
    kapitel_id: str
    satz: str = ""  # Zeichensatz bei zeichen/test: "hiragana", "katakana", "kanji"
    reihen: tuple[str, ...] = ()  # neue Reihen bei typ "zeichen"
    woerter: tuple[str, ...] = ()  # Wort-IDs bei typ "woerter"
    dialog: Dialog | None = None


@dataclass(frozen=True)
class Kapitel:
    id: str
    titel: str
    symbol: str
    beschreibung: str
    lexikon: str  # ID des passenden Lexikon-Eintrags
    stationen: tuple[Station, ...]


@dataclass(frozen=True)
class Thema:
    """Eine Urlaubssituation für die thematischen Vokabellisten."""

    id: str
    titel: str
    symbol: str


@dataclass(frozen=True)
class Course:
    """Der gesamte Inhaltssatz: alle Wörter + der Lernpfad."""

    words: tuple[Word, ...]
    kapitel: tuple[Kapitel, ...]
    themen: tuple[Thema, ...] = ()

    @property
    def stationen(self) -> list[Station]:
        """Alle Stationen in Pfad-Reihenfolge (über alle Kapitel)."""
        return [s for k in self.kapitel for s in k.stationen]

    def words_of(self, station: Station) -> list[Word]:
        """Die Wörter einer Wort-Station in der festgelegten Reihenfolge."""
        nach_id = {w.id: w for w in self.words}
        return [nach_id[wid] for wid in station.woerter]


# ---------------------------------------------------------------------------
# Schrift erkennen
# ---------------------------------------------------------------------------


def ist_kanji(zeichen: str) -> bool:
    """True für ein Kanji (CJK-Schriftzeichen) – auch 々 (Wiederholungszeichen)."""
    return "一" <= zeichen <= "鿿" or zeichen == "々"


def ist_hiragana(zeichen: str) -> bool:
    return "ぁ" <= zeichen <= "ゟ"


def ist_katakana(zeichen: str) -> bool:
    # ー (Längenstrich) zählt zu Katakana, weil es fast nur dort vorkommt.
    return "゠" <= zeichen <= "ヿ"


def erkenne_schrift(text: str) -> str:
    """Bestimmt die Schrift eines Wortes aus seinen Zeichen.

    Beispiele: ねこ -> Hiragana, コーヒー -> Katakana, 駅 -> Kanji,
    食べる -> Kombination (Kanji + Hiragana).
    """
    arten = set()
    for z in text:
        if ist_kanji(z):
            arten.add("Kanji")
        elif ist_katakana(z):
            arten.add("Katakana")
        elif ist_hiragana(z):
            arten.add("Hiragana")
    if len(arten) == 1:
        return arten.pop()
    return "Kombination"


# ---------------------------------------------------------------------------
# Kurzschreibweise für Sätze lesen
# ---------------------------------------------------------------------------

# Ein „Baustein“ der Kurzschrift: [[id]] oder {text|lesung} oder < oder > oder ein Zeichen.
_BAUSTEIN = re.compile(
    r"\[\[(?P<luecke>[^\]]+)\]\]|\{(?P<text>[^|}]+)\|(?P<lesung>[^}]+)\}|(?P<z>.)"
)


def parse_satz(kurzschrift: str, wo: str = "Satz") -> tuple[Segment, ...]:
    """Wandelt die Kurzschreibweise in eine Liste von Segmenten um.

    Aufeinanderfolgender normaler Text wird zu EINEM Segment zusammengefasst.

    Raises:
        ContentError: bei unpaarigen < > oder verschachtelten Zielwörtern.
    """
    segmente: list[Segment] = []
    puffer = ""  # sammelt normalen Text
    im_ziel = False

    def puffer_leeren() -> None:
        nonlocal puffer
        if puffer:
            segmente.append(Segment(puffer, None, im_ziel))
            puffer = ""

    for treffer in _BAUSTEIN.finditer(kurzschrift):
        if treffer.group("luecke"):
            puffer_leeren()
            segmente.append(Segment("", None, False, treffer.group("luecke").strip()))
        elif treffer.group("text"):
            puffer_leeren()
            segmente.append(Segment(treffer.group("text"), treffer.group("lesung"), im_ziel))
        elif treffer.group("z") == "<":
            if im_ziel:
                raise ContentError(f"{wo}: Zwei „<“ hintereinander.")
            puffer_leeren()
            im_ziel = True
        elif treffer.group("z") == ">":
            if not im_ziel:
                raise ContentError(f"{wo}: „>“ ohne vorheriges „<“.")
            puffer_leeren()
            im_ziel = False
        else:
            puffer += treffer.group("z")
    if im_ziel:
        raise ContentError(
            f"{wo}: Das Zielwort wurde mit „<“ geöffnet, aber nie mit „>“ geschlossen."
        )
    puffer_leeren()
    return tuple(segmente)


def _parse_satz_feld(raw, wo: str) -> tuple[Segment, ...]:
    """Akzeptiert die Kurzschrift (Text) ODER die alte Liste aus Segmenten."""
    if isinstance(raw, str):
        return parse_satz(raw, wo)
    return tuple(
        Segment(text=s["text"], lesung=s.get("lesung"), ziel=bool(s.get("ziel", False)))
        for s in raw
    )


# ---------------------------------------------------------------------------
# Wörter laden
# ---------------------------------------------------------------------------

_PFLICHTFELDER = (
    "id",
    "wort",
    "lesung",
    "romaji",
    "bedeutung",
    "satz",
    "satz_romaji",
    "satz_deutsch",
)


def _parse_word(raw: dict, wo: str, schwierigkeit_standard: int) -> Word:
    """Wandelt einen JSON-Eintrag in ein Word um und prüft ihn.

    Raises:
        ContentError: Wenn ein Pflichtfeld fehlt oder ungültig ist.
    """
    for feld in _PFLICHTFELDER:
        if feld not in raw or raw[feld] in ("", None, []):
            raise ContentError(f"{wo}: Das Feld '{feld}' fehlt oder ist leer.")
    wo = f"{wo} ({raw['id']})"

    satz = _parse_satz_feld(raw["satz"], wo)
    # Das Zielwort im Satz muss genau das Wort sein – sonst wüsste die App
    # nicht, welches Wort sie hervorheben soll.
    ziel = "".join(s.text for s in satz if s.ziel)
    if not ziel:
        raise ContentError(f"{wo}: Der Satz braucht ein Zielwort in <…>.")
    if ziel != raw["wort"]:
        raise ContentError(f"{wo}: Das Zielwort „{ziel}“ passt nicht zum Feld 'wort'.")

    # Eine angegebene Schrift muss erlaubt sein; sonst erkennen wir sie selbst.
    schrift = raw.get("schrift") or erkenne_schrift(raw["wort"])
    if schrift not in SCHRIFTEN:
        raise ContentError(f"{wo}: 'schrift' muss eins von {sorted(SCHRIFTEN)} sein.")

    alternativen = raw.get("alternativen", [])
    if not isinstance(alternativen, list) or not all(
        isinstance(a, str) and a for a in alternativen
    ):
        raise ContentError(f"{wo}: 'alternativen' muss eine Liste aus Texten sein.")

    schwierigkeit = int(raw.get("schwierigkeit", schwierigkeit_standard))
    if schwierigkeit not in (1, 2, 3):
        raise ContentError(f"{wo}: 'schwierigkeit' muss 1, 2 oder 3 sein.")

    return Word(
        id=raw["id"],
        wort=raw["wort"],
        lesung=raw["lesung"],
        romaji=raw["romaji"],
        bedeutung=raw["bedeutung"],
        schrift=schrift,
        satz=satz,
        satz_romaji=raw["satz_romaji"],
        satz_deutsch=raw["satz_deutsch"],
        merkhilfe=raw.get("merkhilfe", ""),
        alternativen=tuple(alternativen),
        schwierigkeit=schwierigkeit,
        themen=tuple(raw.get("themen", [])),
        geprueft_von=raw.get("geprueft_von"),
    )


def _lies_json(path: Path) -> dict:
    if not path.exists():
        raise ContentError(f"Die Datei wurde nicht gefunden: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ContentError(f"Die Datei {path.name} ist kein gültiges JSON: {err}") from err


def load_words(ordner: Path) -> list[Word]:
    """Lädt alle Wörter aus den Dateien woerter_*.json im Ordner.

    Raises:
        ContentError: Ordner leer, doppelte IDs, doppelte Bedeutungen oder
            fehlerhafte Einträge.
    """
    dateien = sorted(ordner.glob("woerter_*.json"))
    if not dateien:
        raise ContentError(f"Im Ordner {ordner} gibt es keine Dateien woerter_*.json.")
    words: list[Word] = []
    for datei in dateien:
        daten = _lies_json(datei)
        standard = int(daten.get("schwierigkeit_standard", 1))
        for i, raw in enumerate(daten.get("woerter", [])):
            words.append(_parse_word(raw, f"{datei.name}, Eintrag Nr. {i + 1}", standard))

    # Für Multiple Choice brauchen wir 1 richtige + 3 falsche Antworten.
    if len(words) < 4:
        raise ContentError("Es werden mindestens 4 Wörter benötigt.")

    ids = [w.id for w in words]
    doppelt = sorted({i for i in ids if ids.count(i) > 1})
    if doppelt:
        raise ContentError(f"Doppelte Wort-IDs: {doppelt}")

    # Zwei Wörter mit derselben Bedeutung würden Multiple Choice und Memory
    # mehrdeutig machen (zwei „richtige“ Antworten). Deshalb verbieten wir das.
    bedeutungen = [w.bedeutung for w in words]
    doppelt = sorted({b for b in bedeutungen if bedeutungen.count(b) > 1})
    if doppelt:
        raise ContentError(f"Doppelte Bedeutungen: {doppelt}")
    return words


# ---------------------------------------------------------------------------
# Lernpfad laden
# ---------------------------------------------------------------------------


def _parse_dialog(raw: dict, wo: str, erlaubte_woerter: set[str]) -> Dialog:
    zeilen = []
    for i, z in enumerate(raw.get("zeilen", [])):
        stelle = f"{wo}, Dialogzeile {i + 1}"
        for feld in ("wer", "jp", "de"):
            if not z.get(feld):
                raise ContentError(f"{stelle}: Das Feld '{feld}' fehlt.")
        segmente = parse_satz(z["jp"], stelle)
        zeile = DialogZeile(wer=z["wer"], segmente=segmente, deutsch=z["de"])
        fremd = [wid for wid in zeile.luecken if wid not in erlaubte_woerter]
        if fremd:
            raise ContentError(f"{stelle}: Lücken {fremd} gehören nicht zur Lektion.")
        zeilen.append(zeile)
    dialog = Dialog(titel=raw.get("titel", "Dialog"), zeilen=tuple(zeilen))
    if not dialog.luecken:
        raise ContentError(f"{wo}: Der Dialog braucht mindestens eine Lücke [[…]].")
    return dialog


def _parse_station(raw: dict, kapitel_id: str, wo: str, word_ids: set[str]) -> Station:
    for feld in ("id", "typ", "titel"):
        if not raw.get(feld):
            raise ContentError(f"{wo}: Das Feld '{feld}' fehlt oder ist leer.")
    wo = f"{wo} ({raw['id']})"
    typ = raw["typ"]
    if typ not in STATIONSTYPEN:
        raise ContentError(f"{wo}: 'typ' muss eins von {sorted(STATIONSTYPEN)} sein.")

    woerter = tuple(raw.get("woerter", []))
    if typ == STATION_WOERTER:
        if len(woerter) < 2:
            raise ContentError(f"{wo}: Eine Wort-Lektion braucht mindestens 2 Wörter.")
        unbekannt = [wid for wid in woerter if wid not in word_ids]
        if unbekannt:
            raise ContentError(f"{wo}: Unbekannte Wort-IDs {unbekannt}.")
    elif not raw.get("satz"):
        raise ContentError(f"{wo}: Zeichen- und Test-Stationen brauchen 'satz'.")
    if typ == STATION_ZEICHEN and not raw.get("reihen"):
        raise ContentError(f"{wo}: Eine Zeichen-Station braucht 'reihen'.")

    dialog = _parse_dialog(raw["dialog"], wo, set(woerter)) if raw.get("dialog") else None
    return Station(
        id=raw["id"],
        typ=typ,
        titel=raw["titel"],
        symbol=raw.get("symbol", "📘"),
        kapitel_id=kapitel_id,
        satz=raw.get("satz", ""),
        reihen=tuple(raw.get("reihen", [])),
        woerter=woerter,
        dialog=dialog,
    )


def load_course(ordner: Path) -> Course:
    """Lädt Wörter, Lernpfad und Themen aus dem Datenordner und prüft alles.

    Args:
        ordner: Pfad zum Ordner `data/`.

    Raises:
        ContentError: wenn eine Datei fehlt oder etwas nicht zusammenpasst.
    """
    words = load_words(ordner)
    word_ids = {w.id for w in words}
    daten = _lies_json(ordner / "pfad.json")

    kapitel = []
    for i, kr in enumerate(daten.get("kapitel", [])):
        wo = f"Kapitel Nr. {i + 1}"
        if not kr.get("id") or not kr.get("stationen"):
            raise ContentError(f"{wo}: 'id' oder 'stationen' fehlt.")
        stationen = tuple(
            _parse_station(sr, kr["id"], f"{wo}, Station Nr. {j + 1}", word_ids)
            for j, sr in enumerate(kr["stationen"])
        )
        kapitel.append(
            Kapitel(
                id=kr["id"],
                titel=kr.get("titel", kr["id"]),
                symbol=kr.get("symbol", "📘"),
                beschreibung=kr.get("beschreibung", ""),
                lexikon=kr.get("lexikon", ""),
                stationen=stationen,
            )
        )
    if not kapitel:
        raise ContentError("pfad.json braucht mindestens ein Kapitel.")

    station_ids = [s.id for k in kapitel for s in k.stationen]
    doppelt = sorted({s for s in station_ids if station_ids.count(s) > 1})
    if doppelt:
        raise ContentError(f"Doppelte Stations-IDs: {doppelt}")

    themen = tuple(
        Thema(id=t["id"], titel=t["titel"], symbol=t.get("symbol", "📘"))
        for t in daten.get("themen", [])
    )
    return Course(words=tuple(words), kapitel=tuple(kapitel), themen=themen)

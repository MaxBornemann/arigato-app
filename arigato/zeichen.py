"""Schriftzeichen lernen: Hiragana, Katakana und Kanji Zeichen für Zeichen.

Die Zeichen stehen in data/zeichen_hiragana.json, zeichen_katakana.json und
zeichen_kanji.json, sortiert in „Reihen“ (bei Kana die Zeilen der Silbentabelle,
bei Kanji Themengruppen wie „Zahlen“ oder „Verkehr“).

Die „Antwort“ eines Zeichens ist bei Kana die Umschrift (か -> ka) und bei
Kanji die Bedeutung (山 -> Berg).

Lernregeln (bitte so im Bericht dokumentieren):
    - Jedes Zeichen liegt in einem Fach 1–3 (wie bei den Karteikarten).
      Ein Zeichen, das noch in keinem Fach liegt, ist NEU.
    - Neue Zeichen werden zuerst VORGESTELLT (Zeichen + Antwort + Merkhilfe)
      und danach in Fach 1 gelegt.
    - Direkt nach der Vorstellung kommt EINE Aufgabe zu genau diesem Zeichen
      („Ausprobieren“): bei Kana eine Höraufgabe („Welches Zeichen hörst du?“),
      bei Kanji „Was bedeutet das?“. Sie ändert das Fach NICHT – man hat das
      Zeichen ja gerade erst gesehen. Danach mischt es sich unter die anderen.
    - Höchstens NEU_GLEICHZEITIG Zeichen werden gleichzeitig gelernt.
      Erst wenn eines davon sitzt (Fach 3), kommt ein neues dazu.
    - Richtig ohne Merkhilfe -> ein Fach weiter. Richtig MIT Merkhilfe ->
      Fach bleibt. Falsch -> zurück in Fach 1.
    - Die Aufgabenart hängt vom Fach ab (immer schwerer):
        Fach 1: Antwort auswählen, Zeichen auswählen oder Hören (Multiple Choice)
        Fach 2: zufällig eine dieser Arten oder Eintippen
        Fach 3: Antwort selbst eintippen ODER Zeichen auswählen
      „Hören“ = das Zeichen wird vorgelesen, man wählt das passende Zeichen.
      Das gibt es nur bei Kana (bei Kanji wird ja die Bedeutung gelernt).
    - Reihen kommen AUTOMATISCH nacheinander dazu: Sobald alle Zeichen der
      bisherigen Reihen gelernt sind (mindestens Fach 2), kommt die nächste
      Reihe dazu. Die alten Reihen werden dabei weiter abgefragt.
    - Test: TEST_FRAGEN Fragen über alle bisherigen Reihen. Bestanden ab
      TEST_BESTEHEN (80 %) richtigen Antworten.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

from arigato.content import ContentError, Word
from arigato.eingabe import katakana_zu_hiragana, liste_passt, romaji_passt
from arigato.flashcards import ANZAHL_FAECHER, START_FACH, next_card

NEU_GLEICHZEITIG = 3  # so viele Zeichen werden höchstens gleichzeitig neu gelernt
WIEDERHOLUNG_CHANCE = 0.2  # so oft wird ein schon sicheres Zeichen zur Auffrischung gezeigt
ANZAHL_OPTIONEN = 4
GELERNT_FACH = 2  # ab diesem Fach gilt ein Zeichen als „gelernt“
TEST_FRAGEN = 10
TEST_BESTEHEN = 0.8

# Die drei Zeichensätze: ID -> (Datei, Anzeigename, Art)
ZEICHENSAETZE = {
    "hiragana": ("zeichen_hiragana.json", "Hiragana", "kana"),
    "katakana": ("zeichen_katakana.json", "Katakana", "kana"),
    "kanji": ("zeichen_kanji.json", "Kanji", "kanji"),
}

# Aufgabenarten
ART_VORSTELLEN = "vorstellen"  # neues Zeichen kennenlernen
ART_ANTWORT_WAHL = "antwort_wahl"  # Zeichen sehen -> Umschrift/Bedeutung auswählen
ART_ZEICHEN_WAHL = "zeichen_wahl"  # Umschrift/Bedeutung sehen -> Zeichen auswählen
ART_EINGABE = "eingabe"  # Zeichen sehen -> Umschrift/Bedeutung tippen
ART_HOER_WAHL = "hoer_wahl"  # Zeichen HÖREN -> Zeichen auswählen (nur Kana)

ARTEN_JE_FACH = {
    1: (ART_ANTWORT_WAHL, ART_ZEICHEN_WAHL, ART_HOER_WAHL),
    2: (ART_ANTWORT_WAHL, ART_ZEICHEN_WAHL, ART_HOER_WAHL, ART_EINGABE),
    3: (ART_EINGABE, ART_ZEICHEN_WAHL),
}


@dataclass(frozen=True)
class Zeichen:
    """Ein Schriftzeichen (Kana oder Kanji)."""

    zeichen: str  # z. B. "し" oder "駅"
    antwort: str  # Kana: Umschrift "shi" – Kanji: Bedeutung "Bahnhof"
    merkhilfe: str
    reihe_id: str
    satz_id: str  # "hiragana", "katakana" oder "kanji"
    alternativen: tuple[str, ...] = ()  # weitere richtige Antworten, z. B. ("si",)
    lesungen: str = ""  # nur Kanji: z. B. "エキ" (On) / "みず" (Kun)

    @property
    def ist_kanji(self) -> bool:
        return self.satz_id == "kanji"


@dataclass(frozen=True)
class ZeichenReihe:
    """Eine Reihe, z. B. die か-Reihe (か き く け こ) oder die Kanji-Gruppe „Zahlen“."""

    id: str
    titel: str
    zeichen: tuple[Zeichen, ...]
    hinweis: str = ""  # Tipp für die ganze Reihe
    zusatz: bool = False  # True = Zeichen mit ゛ oder ゜ (kommen nach den Grundzeichen)


@dataclass(frozen=True)
class ZeichenSatz:
    """Ein ganzer Zeichensatz, z. B. alle Hiragana."""

    id: str
    titel: str
    art: str  # "kana" oder "kanji"
    reihen: tuple[ZeichenReihe, ...]

    @property
    def alle(self) -> list[Zeichen]:
        return [z for r in self.reihen for z in r.zeichen]

    @property
    def grundzeichen(self) -> list[Zeichen]:
        return [z for r in self.reihen if not r.zusatz for z in r.zeichen]

    def zeichen_der_reihen(self, reihen_ids: list[str] | tuple[str, ...]) -> list[Zeichen]:
        """Alle Zeichen der angegebenen Reihen (in Tabellen-Reihenfolge)."""
        return [z for r in self.reihen if r.id in reihen_ids for z in r.zeichen]


@dataclass(frozen=True)
class ZeichenTask:
    """Eine Aufgabe zu einem Zeichen."""

    zeichen: str
    art: str
    optionen: tuple[str, ...] = ()
    richtiger_index: int = -1
    # True = die Aufgabe direkt nach der Vorstellung („Ausprobieren“).
    # Sie verschiebt das Zeichen nicht in ein höheres Fach.
    direkt: bool = False

    @property
    def ist_vorstellung(self) -> bool:
        return self.art == ART_VORSTELLEN


# ---------------------------------------------------------------------------
# Laden
# ---------------------------------------------------------------------------


def load_zeichensatz(ordner: Path, satz_id: str) -> ZeichenSatz:
    """Lädt und prüft einen Zeichensatz aus dem Datenordner.

    Raises:
        ContentError: Datei fehlt, ist kein gültiges JSON oder ein Eintrag ist fehlerhaft.
    """
    dateiname, titel, art = ZEICHENSAETZE[satz_id]
    pfad = ordner / dateiname
    if not pfad.exists():
        raise ContentError(f"Die Zeichen-Datei wurde nicht gefunden: {pfad}")
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ContentError(f"{dateiname} ist kein gültiges JSON: {err}") from err

    # Bei Kana heißt das Antwortfeld "romaji", bei Kanji "bedeutung".
    antwort_feld = "bedeutung" if art == "kanji" else "romaji"
    reihen = []
    schon_da: set[str] = set()
    for i, rr in enumerate(daten.get("reihen", [])):
        wo = f"{dateiname}, Reihe Nr. {i + 1}"
        for feld in ("id", "titel", "zeichen"):
            if not rr.get(feld):
                raise ContentError(f"{wo}: Das Feld '{feld}' fehlt oder ist leer.")
        zeichen = []
        for zr in rr["zeichen"]:
            for feld in ("zeichen", antwort_feld):
                if not zr.get(feld):
                    raise ContentError(f"{wo} ({rr['id']}): Ein Zeichen hat kein '{feld}'.")
            if zr["zeichen"] in schon_da:
                raise ContentError(f"{wo}: Das Zeichen {zr['zeichen']} kommt doppelt vor.")
            schon_da.add(zr["zeichen"])
            zeichen.append(
                Zeichen(
                    zeichen=zr["zeichen"],
                    antwort=zr[antwort_feld],
                    merkhilfe=zr.get("merkhilfe", ""),
                    reihe_id=rr["id"],
                    satz_id=satz_id,
                    alternativen=tuple(zr.get("alternativen", [])),
                    lesungen=zr.get("lesungen", ""),
                )
            )
        reihen.append(
            ZeichenReihe(
                id=rr["id"],
                titel=rr["titel"],
                zeichen=tuple(zeichen),
                hinweis=rr.get("hinweis", ""),
                zusatz=bool(rr.get("zusatz", False)),
            )
        )
    if not reihen:
        raise ContentError(f"{dateiname} enthält keine Reihen.")
    return ZeichenSatz(id=satz_id, titel=titel, art=art, reihen=tuple(reihen))


def load_alle_zeichensaetze(ordner: Path) -> dict[str, ZeichenSatz]:
    """Lädt Hiragana, Katakana und Kanji auf einmal."""
    return {satz_id: load_zeichensatz(ordner, satz_id) for satz_id in ZEICHENSAETZE}


# ---------------------------------------------------------------------------
# Status: neu / im Lernen / sicher
# ---------------------------------------------------------------------------


def is_new(faecher: dict[str, int], zeichen: str) -> bool:
    """Ein Zeichen ist neu, wenn es noch in keinem Fach liegt."""
    return zeichen not in faecher


def ist_gelernt(faecher: dict[str, int], zeichen: str) -> bool:
    """Gelernt = mindestens Fach GELERNT_FACH (2)."""
    return faecher.get(zeichen, 0) >= GELERNT_FACH


def ist_sicher(faecher: dict[str, int], zeichen: str) -> bool:
    """Sicher = im letzten Fach (3): zweimal ohne Hilfe richtig, ohne Fehler dazwischen."""
    return faecher.get(zeichen, 0) >= ANZAHL_FAECHER


def status_counts(zeichen: list[Zeichen], faecher: dict[str, int]) -> dict[str, int]:
    """Zählt, wie viele Zeichen neu, im Lernen (Fach 1–2) oder sicher (Fach 3) sind."""
    zaehler = {"neu": 0, "lernen": 0, "sicher": 0}
    for z in zeichen:
        if is_new(faecher, z.zeichen):
            zaehler["neu"] += 1
        elif faecher[z.zeichen] >= ANZAHL_FAECHER:
            zaehler["sicher"] += 1
        else:
            zaehler["lernen"] += 1
    return zaehler


def reihe_gelernt(reihe: ZeichenReihe, faecher: dict[str, int]) -> bool:
    return all(ist_gelernt(faecher, z.zeichen) for z in reihe.zeichen)


def auto_reihen(satz: ZeichenSatz, faecher: dict[str, int]) -> list[str]:
    """Reihen, die AUTOMATISCH geübt werden: alle gelernten + die nächste neue.

    Beispiel: あ- und か-Reihe sind gelernt -> geübt werden あ, か UND さ.
    So kommen Reihen nacheinander dazu, und die alten werden weiter abgefragt.
    """
    ergebnis = []
    for reihe in satz.reihen:
        ergebnis.append(reihe.id)
        if not reihe_gelernt(reihe, faecher):
            break  # diese Reihe wird gerade gelernt – noch keine weitere dazu
    return ergebnis


# ---------------------------------------------------------------------------
# Nächste Aufgabe
# ---------------------------------------------------------------------------


def choose_zeichen(
    pool: list[Zeichen], faecher: dict[str, int], letzte: str | None, rng: random.Random
) -> Zeichen:
    """Wählt das nächste Zeichen (Regeln siehe oben).

    Raises:
        ValueError: wenn `pool` leer ist.
    """
    if not pool:
        raise ValueError("Es sind keine Zeichen ausgewählt.")
    nach_zeichen = {z.zeichen: z for z in pool}
    bekannt = [z.zeichen for z in pool if not is_new(faecher, z.zeichen)]
    neu = [z for z in pool if is_new(faecher, z.zeichen) and z.zeichen != letzte]
    im_lernen = [z for z in bekannt if faecher[z] < ANZAHL_FAECHER]

    # 1) Ein neues Zeichen vorstellen, wenn gerade wenig gelernt wird.
    if neu and len(im_lernen) < NEU_GLEICHZEITIG:
        return neu[0]  # in Tabellen-Reihenfolge: あ, い, う …

    if not bekannt:  # nur neue Zeichen übrig (z. B. pool hat 1 Zeichen)
        return pool[0]

    # 2) Ab und zu ein beliebiges bekanntes Zeichen zur Auffrischung.
    kandidaten = [z for z in bekannt if z != letzte] or bekannt
    if rng.random() < WIEDERHOLUNG_CHANCE:
        return nach_zeichen[rng.choice(kandidaten)]

    # 3) Sonst: ein Zeichen aus dem niedrigsten Fach (wie bei den Karteikarten).
    return nach_zeichen[next_card(faecher, bekannt, letzte, rng)]


def _auswahl_aufgabe(z: Zeichen, art: str, alle: list[Zeichen], rng: random.Random) -> ZeichenTask:
    """Baut eine Multiple-Choice-Aufgabe mit 3 Ablenkern."""
    # Ablenker: andere Zeichen mit ANDERER Antwort (じ und ぢ sind beide „ji“!).
    andere = [a for a in alle if a.antwort != z.antwort]
    if art == ART_ANTWORT_WAHL:
        falsche = sorted({a.antwort for a in andere})
        richtige = z.antwort
    else:  # ART_ZEICHEN_WAHL oder ART_HOER_WAHL: man wählt ein Zeichen
        # Beim Hören ist die Bedingung „andere Antwort“ besonders wichtig:
        # じ und ぢ klingen gleich – beide als Antwort wären unfair.
        falsche = sorted({a.zeichen for a in andere})
        richtige = z.zeichen
    gewaehlt = rng.sample(falsche, k=min(ANZAHL_OPTIONEN - 1, len(falsche)))
    optionen = [richtige, *gewaehlt]
    rng.shuffle(optionen)
    return ZeichenTask(z.zeichen, art, tuple(optionen), optionen.index(richtige))


def make_zeichen_task(
    z: Zeichen, faecher: dict[str, int], alle: list[Zeichen], rng: random.Random
) -> ZeichenTask:
    """Baut eine Aufgabe für ein Zeichen. Die Art hängt vom Fach ab.

    Args:
        alle: Zeichen desselben Satzes, aus denen die Ablenker gezogen werden.
    """
    if is_new(faecher, z.zeichen):
        return ZeichenTask(zeichen=z.zeichen, art=ART_VORSTELLEN)
    arten = ARTEN_JE_FACH[faecher[z.zeichen]]
    if z.ist_kanji:  # bei Kanji gibt es keine Höraufgabe
        arten = tuple(a for a in arten if a != ART_HOER_WAHL)
    art = rng.choice(arten)
    if art == ART_EINGABE:
        return ZeichenTask(zeichen=z.zeichen, art=art)
    return _auswahl_aufgabe(z, art, alle, rng)


def make_erste_uebung(z: Zeichen, alle: list[Zeichen], rng: random.Random) -> ZeichenTask:
    """Die Aufgabe DIREKT nach der Vorstellung eines neuen Zeichens („Ausprobieren“).

    Kana:  Das Zeichen wird vorgelesen -> welches Zeichen war das? (Hören + Erkennen)
    Kanji: Was bedeutet dieses Kanji? (Auswahl)

    Die Aufgabe ist mit `direkt=True` markiert: Sie verschiebt das Zeichen nicht
    in ein höheres Fach (siehe Lernregeln oben).
    """
    art = ART_ANTWORT_WAHL if z.ist_kanji else ART_HOER_WAHL
    aufgabe = _auswahl_aufgabe(z, art, alle, rng)
    return ZeichenTask(
        aufgabe.zeichen, aufgabe.art, aufgabe.optionen, aufgabe.richtiger_index, direkt=True
    )


def beispielwort(z: Zeichen, woerter: list[Word]) -> Word | None:
    """Sucht ein Beispielwort zu einem Kana-Zeichen (für die Aussprache).

    Verglichen wird die LESUNG der Wörter (bei 大きい also おおきい). Katakana
    und Hiragana klingen gleich – deshalb darf ein Katakana-Zeichen wie モ auch
    ein Hiragana-Wort wie もう bekommen, wenn es kein Katakana-Wort damit gibt.

    Reihenfolge der Auswahl:
        1. Wörter in derselben Schrift (ア -> アイス…) vor Wörtern in der anderen
        2. Wörter, deren Lesung mit dem Zeichen ANFÄNGT, vor Wörtern, die es nur enthalten
        3. kürzere Wörter vor längeren (leichter zu hören)

    Args:
        woerter: alle Wörter der App

    Returns:
        Das Wort – oder None (bei Kanji oder wenn keines passt).
    """
    if z.ist_kanji:
        return None
    laut = katakana_zu_hiragana(z.zeichen)  # ア -> あ, あ bleibt あ
    passend = [w for w in woerter if laut in katakana_zu_hiragana(w.lesung)]
    if not passend:
        return None

    def rang(w: Word) -> tuple[int, int, int, str]:
        gleiche_schrift = 0 if z.zeichen in w.lesung else 1
        anfang = 0 if katakana_zu_hiragana(w.lesung).startswith(laut) else 1
        return (gleiche_schrift, anfang, len(w.lesung), w.lesung)

    return min(passend, key=rang)


def aussprache_text(z: Zeichen, beispiel: Word | None = None) -> str:
    """Was beim 🔊-Knopf eines Kana-Zeichens vorgelesen wird.

    Ein einzelnes Zeichen allein klingt bei vielen Sprachausgaben abgehackt.
    Deshalb: Zeichen – Beispielwort – Zeichen, mit kurzen Pausen („。“).
    So sagt man es auch in Japan, wenn man ein Zeichen erklärt:
    „あ。あさ の あ。“ = „a – a wie in asa (Morgen)“.
    """
    if beispiel is None:
        return f"{z.zeichen}。{z.zeichen}。"  # zweimal, damit man es sicher hört
    return f"{z.zeichen}。{beispiel.lesung} の {z.zeichen}。"


def check_zeichen_answer(
    task: ZeichenTask, z: Zeichen, auswahl: int | None = None, eingabe: str | None = None
) -> bool | None:
    """Prüft eine Antwort.

    Returns:
        True = richtig, False = falsch, None = keine Antwort gegeben.
    """
    if task.art == ART_EINGABE:
        if eingabe is None or not eingabe.strip():
            return None
        richtige = [z.antwort, *z.alternativen]
        if z.ist_kanji:
            # Bei Kanji tippt man die Bedeutung: „Erde, Boden“ -> beides zählt.
            teile = [t.strip() for r in richtige for t in r.replace("(", ",").split(",")]
            return liste_passt(eingabe, [t.rstrip(")") for t in teile if t])
        return romaji_passt(eingabe, richtige)
    if auswahl is None:
        return None
    return auswahl == task.richtiger_index


def rate_zeichen(faecher: dict[str, int], zeichen: str, richtig: bool, hilfe: bool) -> int:
    """Verschiebt ein Zeichen nach der Antwort in ein anderes Fach.

    Returns:
        Das neue Fach.
    """
    aktuell = faecher.get(zeichen, START_FACH)
    if not richtig:
        neu = START_FACH
    elif hilfe:
        neu = aktuell  # mit Merkhilfe: Fach bleibt
    else:
        neu = min(ANZAHL_FAECHER, aktuell + 1)
    faecher[zeichen] = neu
    return neu


def introduce_zeichen(faecher: dict[str, int], zeichen: str) -> None:
    """Nach der Vorstellung liegt das Zeichen in Fach 1 (ist also nicht mehr neu)."""
    faecher.setdefault(zeichen, START_FACH)


# ---------------------------------------------------------------------------
# Test
# ---------------------------------------------------------------------------


def make_test(
    pool: list[Zeichen], alle: list[Zeichen], rng: random.Random, anzahl: int = TEST_FRAGEN
) -> list[ZeichenTask]:
    """Erstellt einen Test: `anzahl` Auswahl-Aufgaben zu verschiedenen Zeichen.

    Hat der Pool weniger Zeichen als `anzahl`, kommen Zeichen doppelt vor.
    """
    if not pool:
        raise ValueError("Für einen Test braucht man Zeichen.")
    reihenfolge = rng.sample(pool, k=min(anzahl, len(pool)))
    while len(reihenfolge) < anzahl:
        reihenfolge.append(rng.choice(pool))
    return [
        _auswahl_aufgabe(z, rng.choice((ART_ANTWORT_WAHL, ART_ZEICHEN_WAHL)), alle, rng)
        for z in reihenfolge
    ]


def ist_bestanden(richtig: int, gesamt: int) -> bool:
    """Bestanden ab 80 % richtigen Antworten."""
    return gesamt > 0 and richtig / gesamt >= TEST_BESTEHEN

"""Zeichenblöcke: ein japanisches Wort aus vorgegebenen Zeichen zusammenbauen.

Statt Japanisch zu TIPPEN (dafür bräuchte man eine japanische Tastatur),
bekommt man die Zeichen des Wortes als Blöcke – gemischt mit ein paar
falschen Blöcken – und klickt sie in der richtigen Reihenfolge an.

Beispiel für 電車 (Zug):  [車] [駅] [電] [本]  ->  電 + 車 = 電車 ✓

Regeln für das Zerlegen in Blöcke (bitte so im Bericht dokumentieren):
    - Ein kleines ゃ ゅ ょ (oder ァ ィ ゥ ェ ォ) gehört zum Zeichen davor:
      ちゃ ist EIN Block, denn es ist eine Silbe („cha“).
    - Der Längenstrich ー gehört zum Zeichen davor: コー ist ein Block.
    - Alle anderen Zeichen (auch das kleine っ) sind eigene Blöcke.
    - Ablenker stammen aus anderen Wörtern derselben Schrift.

Außerdem erzeugt dieses Modul die ZERLEGUNG eines Wortes in seine Zeichen
mit Erklärung (z. B. 電 = Elektrizität, ちゃ = cha) – automatisch aus den
Zeichentabellen, damit man sie nicht für jedes Wort von Hand eintragen muss.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import random

from arigato.content import Word, ist_kanji

ANZAHL_ABLENKER = 3

# Kleine Kana, die mit dem Zeichen davor zu einer Silbe verschmelzen
KLEINE_Y = {"ゃ": "a", "ゅ": "u", "ょ": "o", "ャ": "a", "ュ": "u", "ョ": "o"}
KLEINE_VOKALE = {"ぁ": "a", "ぃ": "i", "ぅ": "u", "ぇ": "e", "ぉ": "o",
                 "ァ": "a", "ィ": "i", "ゥ": "u", "ェ": "e", "ォ": "o"}  # fmt: skip
KLEINES_TSU = {"っ", "ッ"}
LAENGENSTRICH = "ー"


def split_bloecke(text: str) -> list[str]:
    """Zerlegt einen Text in Zeichenblöcke (Regeln siehe oben).

    Beispiel: "ちょっと" -> ["ちょ", "っ", "と"], "コーヒー" -> ["コー", "ヒー"]
    """
    bloecke: list[str] = []
    for z in text:
        haengt_an = z in KLEINE_Y or z in KLEINE_VOKALE or z == LAENGENSTRICH
        if haengt_an and bloecke:
            bloecke[-1] += z
        else:
            bloecke.append(z)
    return bloecke


def make_blocks(
    word: Word, alle_woerter: list[Word], rng: random.Random, ablenker: int = ANZAHL_ABLENKER
) -> tuple[str, ...]:
    """Erzeugt die gemischten Blöcke für ein Wort: richtige Blöcke + Ablenker."""
    richtige = split_bloecke(word.wort)
    # Ablenker möglichst aus derselben Schrift, damit es nicht zu leicht wird.
    gleiche_schrift = [w for w in alle_woerter if w.schrift == word.schrift and w.id != word.id]
    quelle = gleiche_schrift or [w for w in alle_woerter if w.id != word.id]
    kandidaten = sorted({b for w in quelle for b in split_bloecke(w.wort)} - set(richtige))
    falsche = rng.sample(kandidaten, k=min(ablenker, len(kandidaten)))
    bloecke = [*richtige, *falsche]
    rng.shuffle(bloecke)
    return tuple(bloecke)


def check_blocks(word: Word, gebaut: str | None) -> bool | None:
    """Prüft das zusammengebaute Wort.

    Returns:
        True = richtig, False = falsch, None = noch nichts gebaut.
    """
    if not gebaut:
        return None
    return gebaut == word.wort


# ---------------------------------------------------------------------------
# Zerlegung eines Wortes in Zeichen (mit Erklärung)
# ---------------------------------------------------------------------------


def _silbe(basis: str, klein: str) -> str:
    """Romaji einer zusammengesetzten Silbe, z. B. ("chi", "ょ") -> "cho"."""
    if klein in KLEINE_Y:
        vokal = KLEINE_Y[klein]
        if basis in ("shi", "chi", "ji"):
            return basis[:-1] + vokal  # sha, cha, ja
        return basis[:-1] + "y" + vokal  # kya, nyu, ryo …
    vokal = KLEINE_VOKALE[klein]
    if basis == "u":
        return "w" + vokal  # ウィ = wi
    return basis[:-1] + vokal  # ファ = fa, ティ = ti, チェ = che


def zerlegung(
    word: Word, kana_romaji: dict[str, str], kanji_bedeutung: dict[str, str]
) -> tuple[tuple[str, str], ...]:
    """Zerlegt ein Wort in Zeichen mit kurzer Erklärung.

    Args:
        kana_romaji:     Zeichen -> Umschrift (aus den Hiragana- und Katakana-Tabellen)
        kanji_bedeutung: Kanji -> Bedeutung (aus der Kanji-Tabelle)

    Returns:
        z. B. für おちゃ: (("お", "o"), ("ちゃ", "cha"))
              für 電車: (("電", "Elektrizität"), ("車", "Wagen, Auto"))
    """
    teile: list[tuple[str, str]] = []
    for z in word.wort:
        if (z in KLEINE_Y or z in KLEINE_VOKALE) and teile and teile[-1][0] in kana_romaji:
            basis_zeichen, basis_romaji = teile[-1]
            teile[-1] = (basis_zeichen + z, _silbe(basis_romaji, z))
        elif z in KLEINES_TSU:
            teile.append((z, "Pause (kleines tsu)"))
        elif z == LAENGENSTRICH:
            teile.append((z, "Vokal lang"))
        elif ist_kanji(z):
            teile.append((z, kanji_bedeutung.get(z, "Kanji")))
        else:
            teile.append((z, kana_romaji.get(z, z)))
    return tuple(teile)

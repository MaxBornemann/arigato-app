"""Prüfen von EIGENEN EINGABEN (Tippen statt Ankreuzen).

Bei Multiple Choice ist eine Antwort immer eindeutig richtig oder falsch.
Beim Tippen ist das schwieriger: Schreibt jemand „wasser“, „Wasser “ oder
„das Wasser“, meint er dasselbe. Dieses Modul macht Eingaben deshalb erst
„vergleichbar“ (normalisieren) und vergleicht dann.

Regeln (bitte so im Bericht dokumentieren):

Deutsche Bedeutung (z. B. Leseübung Stufe 4, Karteikarte Japanisch → Deutsch)
    - Groß-/Kleinschreibung, Leerzeichen und Satzzeichen sind egal.
    - Ein Artikel am Anfang ist egal („der Hund“ = „Hund“).
    - ä/ö/ü/ß dürfen als ae/oe/ue/ss getippt werden.
    - „Lehrer/Lehrerin“ → beide Teile zählen einzeln als richtig.
    - Text in Klammern ist freiwillig: „wie viel (kostet es)“ → „wie viel“ reicht.
    - Weitere richtige Antworten stehen im Feld „alternativen“ der Inhaltsdatei.
    - Bei längeren Wörtern (ab 6 Buchstaben) wird EIN Tippfehler verziehen.
      Bei kurzen Wörtern nicht – sonst wäre „Tisch“ für „Fisch“ richtig.

Japanische Lesung (z. B. Karteikarte Deutsch → Japanisch, Hiragana-Übung)
    - Erlaubt sind Hiragana, Katakana oder Romaji.
    - Verschiedene Romaji-Schreibweisen zählen gleich: shi = si, chi = ti,
      tsu = tu, fu = hu, ji = zi.
    - Lange Vokale dürfen verschieden geschrieben werden:
      „arigatou“ = „arigato“ = „arigatō“, „koohii“ = „kohi“ = „kōhī“.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import re
import unicodedata
from enum import Enum

from arigato.content import Word

# Ab dieser Länge wird ein Tippfehler verziehen (siehe Erklärung oben).
MIN_LAENGE_FUER_TIPPFEHLER = 6

# Artikel, die am Anfang einer deutschen Antwort ignoriert werden.
ARTIKEL = ("der", "die", "das", "den", "dem", "ein", "eine", "einen")

_UMLAUTE = {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}

# Romaji mit Längenstrich (ō) → zwei Buchstaben (ou).
_MAKRONEN = {"ā": "aa", "ī": "ii", "ū": "uu", "ē": "ee", "ō": "ou"}

# Verschiedene Umschrift-Systeme auf EINE Schreibweise bringen.
# Die Reihenfolge ist wichtig: erst „tsu“, dann „sh“ usw.
_SCHREIBWEISEN = (
    ("tsu", "tu"),
    ("shi", "si"),
    ("chi", "ti"),
    ("sh", "sy"),
    ("ch", "ty"),
    ("ji", "zi"),
    ("j", "zy"),
    ("fu", "hu"),
)

# Japanische Schriftzeichen: Hiragana, Katakana (mit ー) und Kanji.
# Damit erkennen wir, ob jemand auf Japanisch sucht. („kōhī“ ist KEIN Japanisch,
# obwohl ō und ī keine normalen a–z-Buchstaben sind.)
_JAPANISCHE_ZEICHEN = re.compile(r"[぀-ヿ一-鿿]")

# Lange Vokale auf einen Buchstaben kürzen.
_LANGE_VOKALE = (("ou", "o"), ("oo", "o"), ("uu", "u"), ("aa", "a"), ("ii", "i"), ("ee", "e"))


class Treffer(str, Enum):
    """Wie gut passt eine getippte Antwort?"""

    GENAU = "genau"
    TIPPFEHLER = "tippfehler"  # richtig, aber mit einem kleinen Tippfehler


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------


def hat_inhalt(text: str | None) -> bool:
    """True, wenn die Eingabe mindestens einen Buchstaben oder ein Zeichen enthält.

    „   “ oder „?!“ zählen als leer bzw. ungültig.
    """
    if not text:
        return False
    return any(zeichen.isalpha() for zeichen in text)


def tippabstand(a: str, b: str) -> int:
    """Wie viele Tipp-Schritte trennen zwei Wörter? (Levenshtein-Abstand)

    Ein Schritt ist: einen Buchstaben einfügen, löschen oder austauschen.
    Beispiel: „Wassr“ → „Wasser“ = 1 Schritt (ein „e“ einfügen).

    So funktioniert es: Wir gehen Buchstabe für Buchstabe durch beide Wörter
    und merken uns in einer Liste, wie viele Schritte man bis zur jeweiligen
    Stelle mindestens braucht.
    """
    vorherige_zeile = list(range(len(b) + 1))
    for i, buchstabe_a in enumerate(a, start=1):
        zeile = [i]
        for j, buchstabe_b in enumerate(b, start=1):
            einfuegen = zeile[j - 1] + 1
            loeschen = vorherige_zeile[j] + 1
            ersetzen = vorherige_zeile[j - 1] + (buchstabe_a != buchstabe_b)
            zeile.append(min(einfuegen, loeschen, ersetzen))
        vorherige_zeile = zeile
    return vorherige_zeile[-1]


def normalisiere_deutsch(text: str) -> str:
    """Macht eine deutsche Antwort vergleichbar.

    Beispiel: „  Der Lehrer! “ → „lehrer“
    """
    text = text.strip().lower()
    for umlaut, ersatz in _UMLAUTE.items():
        text = text.replace(umlaut, ersatz)
    woerter = re.findall(r"[a-z]+", text)  # nur Buchstaben a–z behalten
    # Artikel am Anfang weglassen (aber nicht, wenn es das einzige Wort ist).
    while len(woerter) > 1 and woerter[0] in ARTIKEL:
        woerter = woerter[1:]
    return "".join(woerter)


def normalisiere_romaji(text: str) -> str:
    """Macht eine Romaji-Eingabe vergleichbar.

    Beispiel: „Arigatō“ → „arigato“, „shi“ → „si“, „koohii“ → „kohi“
    """
    text = text.strip().lower()
    for makron, ersatz in _MAKRONEN.items():
        text = text.replace(makron, ersatz)
    text = re.sub(r"[^a-z]", "", text)  # Leerzeichen, Bindestriche usw. entfernen
    for alt, neu in _SCHREIBWEISEN:
        text = text.replace(alt, neu)
    # So lange kürzen, bis sich nichts mehr ändert (z. B. „ooo“ → „o“).
    vorher = None
    while vorher != text:
        vorher = text
        for alt, neu in _LANGE_VOKALE:
            text = text.replace(alt, neu)
        text = text.replace("nn", "n")
    return text


def katakana_zu_hiragana(text: str) -> str:
    """Wandelt Katakana in Hiragana um (コーヒー → こーひー).

    Im Unicode-Zeichensatz steht jedes Katakana-Zeichen genau 96 (= 0x60)
    Plätze hinter dem passenden Hiragana-Zeichen. Wir rechnen also nur um.
    """
    return "".join(chr(ord(z) - 0x60) if "ァ" <= z <= "ヶ" else z for z in text)


def _japanisch_vereinheitlichen(text: str) -> str:
    """Entfernt Leerzeichen und Satzzeichen und wandelt Katakana in Hiragana um."""
    # NFKC macht z. B. halbbreite Katakana (ｺｰﾋｰ) zu normalen (コーヒー).
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[\s。、！？!?.,]", "", text)
    return katakana_zu_hiragana(text)


# ---------------------------------------------------------------------------
# Die eigentlichen Prüfungen
# ---------------------------------------------------------------------------


def bedeutung_varianten(word: Word) -> set[str]:
    """Alle Schreibweisen der Bedeutung, die als richtig zählen (normalisiert)."""
    teile = [*word.bedeutung.split("/"), *word.alternativen]
    varianten: set[str] = set()
    for teil in teile:
        ohne_klammer = re.sub(r"\(.*?\)", " ", teil)  # „wie viel (kostet es)“ → „wie viel“
        mit_klammer = teil.replace("(", " ").replace(")", " ")  # → „wie viel kostet es“
        for variante in (ohne_klammer, mit_klammer):
            normal = normalisiere_deutsch(variante)
            if normal:
                varianten.add(normal)
    return varianten


def pruefe_bedeutung(eingabe: str, word: Word) -> Treffer | None:
    """Prüft eine getippte deutsche Bedeutung.

    Returns:
        Treffer.GENAU, Treffer.TIPPFEHLER oder None (= falsch).
    """
    return _vergleiche(eingabe, bedeutung_varianten(word))


def liste_passt(eingabe: str, richtige: list[str] | tuple[str, ...]) -> bool:
    """True, wenn eine deutsche Eingabe zu einer der richtigen Antworten passt.

    Wird z. B. bei Kanji benutzt: 山 -> „Berg“.
    """
    varianten = {normalisiere_deutsch(r) for r in richtige} - {""}
    return _vergleiche(eingabe, varianten) is not None


def _vergleiche(eingabe: str, varianten: set[str]) -> Treffer | None:
    """Vergleicht eine Eingabe mit allen richtigen (normalisierten) Varianten."""
    normal = normalisiere_deutsch(eingabe)
    if not normal:
        return None
    if normal in varianten:
        return Treffer.GENAU
    for variante in varianten:
        if len(variante) >= MIN_LAENGE_FUER_TIPPFEHLER and tippabstand(normal, variante) <= 1:
            return Treffer.TIPPFEHLER
    return None


def romaji_passt(eingabe: str, richtige: list[str] | tuple[str, ...]) -> bool:
    """True, wenn die Romaji-Eingabe zu einer der richtigen Umschriften passt."""
    normal = normalisiere_romaji(eingabe)
    return bool(normal) and any(normal == normalisiere_romaji(r) for r in richtige)


def pruefe_lesung(eingabe: str, word: Word) -> bool:
    """Prüft eine getippte japanische Lesung (Hiragana, Katakana oder Romaji).

    Beispiele für das Wort コーヒー: „コーヒー“, „こーひー“, „koohii“, „kōhī“ → richtig.
    """
    text = _japanisch_vereinheitlichen(eingabe)
    if not text:
        return False
    # 1) Genau das Wort selbst (z. B. 水) oder seine Lesung in Kana (みず)?
    if text in (_japanisch_vereinheitlichen(word.wort), _japanisch_vereinheitlichen(word.lesung)):
        return True
    # 2) Sonst als Romaji vergleichen.
    return romaji_passt(text, [word.romaji])


# ---------------------------------------------------------------------------
# Suche im Wortschatz
# ---------------------------------------------------------------------------


def passt_zur_suche(word: Word, suche: str) -> bool:
    """Passt ein Wort zu einem Suchtext? (Deutsch, Japanisch oder Romaji)

    Ein Wort passt, wenn der Suchtext in einer dieser Angaben VORKOMMT:
        - im japanischen Wort oder seiner Lesung (Katakana = Hiragana: コーヒー = こーひー)
        - in der deutschen Bedeutung („kaffee“ findet „Kaffee“)
        - in der Umschrift („itadaki“ findet „itadakimasu“)

    Wichtig: Jeder Vergleich zählt nur, wenn nach dem Vereinheitlichen noch etwas
    übrig ist. Früher wurde aus „いただきます“ beim deutschen Vergleich ein leerer
    Text – und ein leerer Text steckt in JEDEM Wort. Deshalb blieb die ganze Liste
    stehen.
    """
    if not suche.strip():
        return True  # keine Suche -> alles anzeigen

    # 1) Japanisch: Katakana und Hiragana gleich behandeln.
    japanisch = _japanisch_vereinheitlichen(suche)
    if _JAPANISCHE_ZEICHEN.search(japanisch):
        return japanisch in _japanisch_vereinheitlichen(
            word.wort
        ) or japanisch in _japanisch_vereinheitlichen(word.lesung)

    # 2) Deutsch: Groß-/Kleinschreibung und Umlaute egal.
    deutsch = normalisiere_deutsch(suche)
    if deutsch and deutsch in normalisiere_deutsch(word.bedeutung):
        return True

    # 3) Romaji: verschiedene Schreibweisen gleich (shi = si, koohii = kohi).
    romaji = normalisiere_romaji(suche)
    return bool(romaji) and romaji in normalisiere_romaji(word.romaji)

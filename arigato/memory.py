"""Memory-Spiel: Paare finden (z. B. ねこ ↔ Katze oder あ ↔ a).

Spielregeln (bitte so im Bericht dokumentieren):
    - Alle Karten liegen verdeckt. Man deckt nacheinander zwei Karten auf.
    - Gehören beide zusammen (gleiches Paar), bleiben sie offen liegen.
    - Gehören sie nicht zusammen, bleiben sie kurz offen, damit man sie sich
      merken kann. Beim nächsten Klick werden sie wieder umgedreht.
    - Jedes Aufdecken von zwei Karten zählt als ein Zug.
    - Das Spiel ist geschafft, wenn alle Paare gefunden sind.

Memory ist ein Übungsspiel zum Einprägen. Es verändert NICHT die Hilfestufen
der Leseübung (dort zählen nur Antworten im Satz).

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

ANZAHL_PAARE = 6  # 6 Paare = 12 Karten, passt gut in ein Raster aus 4 × 3

# Mögliche Ergebnisse eines Klicks
IGNORIERT = "ignoriert"  # Karte ist schon offen oder gefunden
ERSTE_KARTE = "erste"  # erste Karte eines Zuges aufgedeckt
PAAR = "paar"  # zweite Karte passt -> Paar gefunden
KEIN_PAAR = "kein_paar"  # zweite Karte passt nicht


@dataclass(frozen=True)
class MemoryKarte:
    """Eine Karte im Spiel.

    Attribute:
        paar_id: Zwei Karten mit derselben paar_id gehören zusammen.
        text:    Was auf der Karte steht, wenn sie aufgedeckt ist.
        seite:   "a" (z. B. Japanisch) oder "b" (z. B. Deutsch) – für die Gestaltung.
    """

    paar_id: str
    text: str
    seite: str


@dataclass
class MemoryGame:
    """Zustand EINES Memory-Spiels (lebt nur im Arbeitsspeicher)."""

    karten: list[MemoryKarte]
    offen: list[int] = field(default_factory=list)  # aufgedeckt, aber noch kein Paar
    gefunden: set[int] = field(default_factory=set)  # Positionen gefundener Karten
    zuege: int = 0

    @property
    def fertig(self) -> bool:
        return len(self.gefunden) == len(self.karten)

    @property
    def paare_gesamt(self) -> int:
        return len(self.karten) // 2

    @property
    def paare_gefunden(self) -> int:
        return len(self.gefunden) // 2

    def ist_sichtbar(self, index: int) -> bool:
        """Soll die Karte an dieser Position aufgedeckt angezeigt werden?"""
        return index in self.offen or index in self.gefunden


def new_game(paare: list[tuple[str, str, str]], rng: random.Random) -> MemoryGame:
    """Erstellt ein neues Spiel und mischt die Karten.

    Args:
        paare: Liste aus (paar_id, Text Seite a, Text Seite b),
               z. B. [("neko", "ねこ", "Katze"), ...]
        rng:   Zufallsgenerator (in Tests mit festem Startwert)

    Raises:
        ValueError: wenn weniger als 2 Paare übergeben werden.
    """
    if len(paare) < 2:
        raise ValueError("Für ein Memory braucht man mindestens 2 Paare.")
    karten = []
    for paar_id, text_a, text_b in paare:
        karten.append(MemoryKarte(paar_id, text_a, "a"))
        karten.append(MemoryKarte(paar_id, text_b, "b"))
    rng.shuffle(karten)
    return MemoryGame(karten=karten)


def flip(game: MemoryGame, index: int) -> str:
    """Deckt die Karte an Position `index` auf und wertet den Zug aus.

    Verändert `game` direkt.

    Returns:
        IGNORIERT, ERSTE_KARTE, PAAR oder KEIN_PAAR
    """
    if not 0 <= index < len(game.karten):
        return IGNORIERT

    # Lagen noch zwei falsche Karten offen? Dann jetzt wieder umdrehen.
    # (Das passiert ZUERST – so darf man auch eine dieser beiden Karten anklicken.)
    if len(game.offen) == 2:
        game.offen.clear()

    if game.ist_sichtbar(index):
        return IGNORIERT  # Karte ist schon offen oder gefunden

    game.offen.append(index)
    if len(game.offen) == 1:
        return ERSTE_KARTE

    # Zweite Karte des Zuges
    game.zuege += 1
    erste, zweite = game.offen
    if game.karten[erste].paar_id == game.karten[zweite].paar_id:
        game.gefunden.update(game.offen)
        game.offen.clear()
        return PAAR
    return KEIN_PAAR  # beide bleiben offen, bis zum nächsten Klick


def choose_pairs(
    kandidaten: list[tuple[str, str, str]], rng: random.Random, anzahl: int = ANZAHL_PAARE
) -> list[tuple[str, str, str]]:
    """Wählt zufällig bis zu `anzahl` Paare aus.

    Paare mit doppeltem Text werden übersprungen. Beispiel: じ und ぢ werden
    beide „ji“ gelesen – mit beiden im Spiel gäbe es zwei passende Karten
    für „ji“, und das Spiel wäre unfair.
    """
    gemischt = list(kandidaten)
    rng.shuffle(gemischt)
    gewaehlt: list[tuple[str, str, str]] = []
    schon_da: set[str] = set()
    for paar in gemischt:
        _, text_a, text_b = paar
        if text_a in schon_da or text_b in schon_da:
            continue
        gewaehlt.append(paar)
        schon_da.update((text_a, text_b))
        if len(gewaehlt) == anzahl:
            break
    return gewaehlt

"""Gemeinsame Bausteine für alle Seiten: Daten, Zustand, Aligato, Audio, Blöcke, Memory.

Wie Streamlit funktioniert (wichtig zum Verstehen!):
    Bei JEDEM Klick läuft das Skript komplett von oben nach unten neu.
    Alles, was sich die App merken soll, liegt deshalb in st.session_state
    (ein Wörterbuch, das zwischen den Durchläufen erhalten bleibt).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from arigato.bloecke import zerlegung
from arigato.config import load_settings
from arigato.content import Course, Station, Word, load_course
from arigato.learning import MAX_STUFE
from arigato.lexikon import LexikonEintrag, load_lexikon
from arigato.memory import MemoryGame, flip
from arigato.path import StationStatus, station_statuses, wachstum
from arigato.render import audio_html, blocks_display_html, speech_html
from arigato.statistik import aktueller_streak, notiere_lerntag
from arigato.storage import save_progress
from arigato.zeichen import Zeichen, ZeichenSatz, load_alle_zeichensaetze

settings = load_settings()


# ---------------------------------------------------------------------------
# Daten (werden nur EINMAL geladen und dann zwischengespeichert)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Daten:
    """Alle Lerninhalte an einem Ort – plus praktische Nachschlage-Tabellen."""

    course: Course
    saetze: dict[str, ZeichenSatz]  # "hiragana", "katakana", "kanji"
    lexikon: tuple[LexikonEintrag, ...]
    words_by_id: dict[str, Word]
    stations_by_id: dict[str, Station]
    kapitel_woerter: dict[str, list[Word]]  # Kapitel-ID -> alle Wörter des Kapitels
    zeichen_by_char: dict[str, Zeichen]
    kana_romaji: dict[str, str]  # あ -> a, カ -> ka (für die Zeichen-Zerlegung)
    kanji_bedeutung: dict[str, str]  # 駅 -> Bahnhof


@st.cache_resource
def lade_daten(ordner: str) -> Daten:
    """Lädt alle Inhalte. Wirft ContentError, wenn etwas nicht stimmt (siehe app.py)."""
    pfad = Path(ordner)
    course = load_course(pfad)
    saetze = load_alle_zeichensaetze(pfad)
    words_by_id = {w.id: w for w in course.words}
    kapitel_woerter = {
        k.id: [words_by_id[wid] for s in k.stationen for wid in s.woerter] for k in course.kapitel
    }
    alle_zeichen = [z for satz in saetze.values() for z in satz.alle]
    return Daten(
        course=course,
        saetze=saetze,
        lexikon=load_lexikon(pfad / "lexikon.json"),
        words_by_id=words_by_id,
        stations_by_id={s.id: s for s in course.stationen},
        kapitel_woerter=kapitel_woerter,
        zeichen_by_char={z.zeichen: z for z in alle_zeichen},
        kana_romaji={z.zeichen: z.antwort for z in alle_zeichen if not z.ist_kanji},
        kanji_bedeutung={z.zeichen: z.antwort for z in alle_zeichen if z.ist_kanji},
    )


def daten() -> Daten:
    return lade_daten(str(settings.daten_ordner))


# ---------------------------------------------------------------------------
# Zustand und Speichern
# ---------------------------------------------------------------------------


def state():
    """Kurzer Name für st.session_state."""
    return st.session_state


def save() -> None:
    """Speichert den Fortschritt; merkt sich eine Warnung, falls es scheitert."""
    try:
        save_progress(settings.fortschritt_pfad, st.session_state.saved)
    except OSError as fehler:
        # Nach st.rerun() wäre eine direkte Meldung weg – daher merken wir sie uns.
        st.session_state.saved.warnung = (
            f"Dein Fortschritt konnte nicht gespeichert werden: {fehler}"
        )


def gelernt() -> None:
    """Merkt sich: Heute wurde gelernt (für den Lernstreak und Aligatos Laune).

    Beim ersten Lernen des Tages gibt es eine kleine Erfolgsmeldung.
    Gespeichert wird danach von der aufrufenden Funktion mit save().
    """
    saved = st.session_state.saved
    if notiere_lerntag(saved.lerntage, date.today()):
        tage = aktueller_streak(saved.lerntage, date.today())
        if tage > 1:
            st.session_state.meldung = f"🔥 Lernstreak: {tage} Tage in Folge – Aligato freut sich!"
        else:
            st.session_state.meldung = "🔥 Dein Lernstreak hat begonnen! Komm morgen wieder."


def gehe_zu(seite: str) -> None:
    """Wechselt die Seite und zeichnet neu."""
    st.session_state.seite = seite
    st.rerun()


def statuses() -> list[StationStatus]:
    """Aktueller Zustand aller Stationen im Lernpfad (aus dem Fortschritt berechnet)."""
    d, saved = daten(), st.session_state.saved
    return station_statuses(d.course, d.saetze, saved.fortschritt, saved.zeichen, saved.tests)


def aligato_wachstum() -> int:
    return wachstum(statuses())


def stufen_punkte(stufe: int) -> str:
    """Zeigt die Hilfestufe als Punkte: ●●○○ = Stufe 2 von 4."""
    return "●" * stufe + "○" * (MAX_STUFE - stufe)


def zerlegung_von(word: Word) -> tuple[tuple[str, str], ...]:
    """Zeichen-Zerlegung eines Wortes (automatisch aus den Zeichentabellen)."""
    d = daten()
    return zerlegung(word, d.kana_romaji, d.kanji_bedeutung)


# ---------------------------------------------------------------------------
# Kleine Anzeige-Bausteine
# ---------------------------------------------------------------------------


def sprich(stimmung: str, titel: str, text: str = "") -> None:
    """Aligato sagt etwas (Sprechblase). Er hat dabei seine aktuelle Größe."""
    st.markdown(speech_html(stimmung, titel, text, aligato_wachstum()), unsafe_allow_html=True)


def audio(text: str, beschriftung: str = "Anhören") -> None:
    """Ein 🔊-Knopf, der `text` vorliest (Sprachausgabe des Browsers)."""
    components.html(audio_html(text, beschriftung), height=46)


def html(inhalt: str) -> None:
    """Zeigt selbst gebautes HTML an (Abkürzung)."""
    st.markdown(inhalt, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Zeichenblöcke (Wort aus Blöcken zusammenbauen)
# ---------------------------------------------------------------------------


def bloecke_baukasten(schluessel: str, bloecke: tuple[str, ...]) -> tuple[str, bool, bool]:
    """Zeichnet die Blöcke als Knöpfe und das bisher gebaute Wort.

    Die gewählten Blöcke werden als Liste von Positionen gespeichert, z. B.
    [2, 0] = erst der dritte, dann der erste Block. (Positionen statt Texte,
    weil derselbe Text mehrmals vorkommen kann, z. B. い in いいえ.)

    Args:
        schluessel: eindeutiger Name für diese Aufgabe (für st.session_state)
        bloecke:    die gemischten Blöcke

    Returns:
        (gebautes Wort, wurde „Prüfen“ gedrückt?, wurde „Weiß ich nicht“ gedrückt?)
    """
    name = f"{schluessel}_wahl"
    if name not in st.session_state:
        st.session_state[name] = []
    gewaehlt: list[int] = st.session_state[name]
    gebaut = "".join(bloecke[i] for i in gewaehlt)
    html(blocks_display_html(gebaut))

    pro_reihe = min(6, max(3, len(bloecke)))
    for start in range(0, len(bloecke), pro_reihe):
        spalten = st.columns(pro_reihe)
        for versatz, spalte in enumerate(spalten):
            i = start + versatz
            if i >= len(bloecke):
                break
            # Der key "blk_…" gibt dem Knopf seine Gestaltung (siehe styles.py).
            if spalte.button(
                bloecke[i], key=f"blk_{schluessel}_{i}", width="stretch", disabled=i in gewaehlt
            ):
                gewaehlt.append(i)
                st.rerun()

    k1, k2, k3 = st.columns(3)
    if k1.button("⌫ Zurück", key=f"{schluessel}_zurueck", width="stretch", disabled=not gewaehlt):
        gewaehlt.pop()
        st.rerun()
    pruefen = k2.button("Prüfen ✓", key=f"{schluessel}_pruefen", type="primary", width="stretch")
    weiss = k3.button("Weiß ich nicht", key=f"{schluessel}_weiss", width="stretch")
    return gebaut, pruefen, weiss


# ---------------------------------------------------------------------------
# Memory-Spielfeld (für die Memory-Seite UND die Memory-Runde in Lektionen)
# ---------------------------------------------------------------------------


def memory_spielfeld(game: MemoryGame, schluessel: str) -> str | None:
    """Zeichnet das Spielfeld. Jede Karte ist ein Knopf.

    Returns:
        Das Ergebnis eines Klicks (z. B. "paar") oder None, wenn nicht geklickt wurde.
        Nach einem Klick ruft die aufrufende Seite st.rerun() auf.
    """
    st.markdown(
        f"**Paare gefunden:** {game.paare_gefunden} von {game.paare_gesamt} · "
        f"**Züge:** {game.zuege}"
    )
    spalten_pro_reihe = 4
    for start in range(0, len(game.karten), spalten_pro_reihe):
        spalten = st.columns(spalten_pro_reihe)
        for versatz, spalte in enumerate(spalten):
            i = start + versatz
            if i >= len(game.karten):
                break
            karte = game.karten[i]
            if i in game.gefunden:
                zustand = "gefunden"
            elif i in game.offen:
                zustand = "falsch" if len(game.offen) == 2 else "offen"
            else:
                zustand = "zu"
            sichtbar = zustand != "zu"
            # Der key bestimmt die CSS-Klasse (siehe styles.py) und damit die Farbe.
            seite = "_seitejp" if sichtbar and karte.seite == "a" else ""
            if spalte.button(
                karte.text if sichtbar else "🐊",
                key=f"mem_{schluessel}_{i}_{zustand}{seite}",
                width="stretch",
                disabled=zustand == "gefunden",
            ):
                return flip(game, i)
    if len(game.offen) == 2:
        st.caption("Kein Paar – merk dir die beiden Karten! Klick auf eine neue Karte.")
    return None

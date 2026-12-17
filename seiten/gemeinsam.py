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
from arigato.render import audio_html, blocks_display_html, speech_html, vokabel_tabelle_html
from arigato.speicherort import SpeicherError, waehle_speicher
from arigato.statistik import aktueller_streak, notiere_lerntag
from arigato.storage import daten_zu_dict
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


@st.cache_resource
def speicher():
    """Der Speicherort für Konten und Fortschritt (einmal angelegt, dann wiederverwendet).

    Online (Supabase), wenn in den Streamlit-Secrets Zugangsdaten stehen – sonst lokal.
    """
    try:
        secrets = st.secrets.to_dict()
    except Exception:  # keine secrets.toml vorhanden -> lokal speichern
        secrets = None
    return waehle_speicher(secrets, settings.konten_ordner)


def save() -> None:
    """Speichert den Fortschritt des angemeldeten Kontos.

    Klappt es nicht (z. B. keine Internetverbindung), merken wir uns eine
    Warnung – nach st.rerun() wäre eine direkte Meldung sonst weg.
    """
    s = st.session_state
    if not s.get("benutzer"):
        return
    try:
        speicher().daten_speichern(s.benutzer, daten_zu_dict(s.saved))
        s.saved.warnung = None
    except SpeicherError as fehler:
        s.saved.warnung = str(fehler)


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


def ist_dunkel() -> bool:
    """True, wenn Streamlit gerade im Darkmode läuft (für passende Farben)."""
    try:
        return st.context.theme.type == "dark"
    except AttributeError:  # sehr alte Streamlit-Version ohne st.context.theme
        return False


def audio(text: str, beschriftung: str = "Anhören", tempo: float = 0.85) -> None:
    """Ein 🔊-Knopf, der `text` vorliest (Sprachausgabe des Browsers).

    tempo: Sprechgeschwindigkeit (1.0 = normal, kleiner = langsamer)
    """
    components.html(audio_html(text, beschriftung, ist_dunkel(), tempo), height=46)


def vokabel_tabelle(zeilen: list[dict[str, object]], vorlesen_texte: list[str]) -> None:
    """Tabelle mit einem 🔊-Knopf je Zeile (Wortschatz). Scrollt bei vielen Wörtern."""
    hoehe = min(620, 64 + 41 * len(zeilen))
    components.html(
        vokabel_tabelle_html(zeilen, vorlesen_texte, ist_dunkel()), height=hoehe, scrolling=True
    )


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
    # Der Rahmen (container) bekommt einen key -> CSS-Klasse "st-key-memfeld_…".
    # Darüber sorgt styles.py dafür, dass auf dem Handy ZWEI Karten nebeneinander
    # stehen (Streamlit würde die Spalten sonst alle untereinander stapeln).
    feld = st.container(key=f"memfeld_{schluessel}")
    for start in range(0, len(game.karten), spalten_pro_reihe):
        spalten = feld.columns(spalten_pro_reihe)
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
            # Lange Texte bekommen eine kleinere Schrift (japanische Zeichen sind breiter).
            grenze = 5 if karte.seite == "a" else 11
            laengstes_wort = max((len(w) for w in karte.text.split()), default=0)
            lang = ""
            if sichtbar and laengstes_wort > 12:
                lang = "_sehrlang"  # z. B. „Entschuldigung“: noch kleiner, sonst bricht es
            elif sichtbar and len(karte.text) > grenze:
                lang = "_lang"
            if spalte.button(
                karte.text if sichtbar else "🐊",
                key=f"mem_{schluessel}_{i}_{zustand}{seite}{lang}",
                width="stretch",
                disabled=zustand == "gefunden",
            ):
                return flip(game, i)
    if len(game.offen) == 2:
        st.caption("Kein Paar – merk dir die beiden Karten! Klick auf eine neue Karte.")
    return None


# ---------------------------------------------------------------------------
# Station geschafft: Wie geht es weiter?
# ---------------------------------------------------------------------------


def station_fertig_auswahl(titel: str, text: str, wiederholen_text: str, wiederholen) -> None:
    """Zeigt „Geschafft!“ und fragt: wiederholen, zurück zum Lernpfad oder nächste Station?

    Args:
        titel, text:      Überschrift und Erklärung in der grünen Box
        wiederholen_text: Beschriftung des Wiederholen-Knopfs, z. B. „🔁 Lektion wiederholen“
        wiederholen:      Funktion, die beim Klick auf „wiederholen“ ausgeführt wird
    """
    from arigato.path import current_station

    naechste = current_station(statuses())
    html(
        f'<div class="geschafft"><div class="geschafft-titel">🎉 {titel}</div>'
        f'<div class="geschafft-text">{text}</div></div>'
    )
    c1, c2, c3 = st.columns(3)
    if c1.button(wiederholen_text, key="fertig_wiederholen", width="stretch"):
        wiederholen()
        st.rerun()
    if c2.button("🗺️ Zurück zum Lernpfad", key="fertig_pfad", width="stretch"):
        gehe_zu("pfad")
    if naechste is not None and c3.button(
        f"▶ {naechste.station.symbol} {naechste.station.titel}",
        key="fertig_weiter",
        type="primary",
        width="stretch",
        help="Weiter zur nächsten Station im Lernpfad",
    ):
        from seiten.lernpfad import station_starten  # erst hier, sonst Import-Kreis

        station_starten(naechste.station.id)

"""Arigato – Japanisch lesen mit Aligato (Streamlit-Oberfläche).

Starten mit:  streamlit run app.py
       oder:  python app.py   (bzw. in PyCharm einfach auf den grünen Pfeil ▶)

Diese Datei ist der EINSTIEG: Sie lädt die Inhalte, legt den Zustand an und
zeigt die passende Seite. Die Seiten selbst stehen im Ordner `seiten/`, die
Lernregeln im Paket `arigato/` (Trennung der Aufgaben, CQ-02):

    arigato/learning.py   – Hilfestufen, Auswertung, Feedback, Wiederholung
    arigato/lektion.py    – Ablauf einer Lektion (abwechselnde Aufgaben, Memory, Dialog)
    arigato/zeichen.py    – Schriftzeichen lernen (Hiragana, Katakana, Kanji), Tests
    arigato/bloecke.py    – Zeichenblöcke und Zeichen-Zerlegung
    arigato/eingabe.py    – eigene Eingaben prüfen
    arigato/path.py       – Lernpfad und Aligatos Wachstum
    arigato/statistik.py  – Statistik, Lernstreak und Aligatos Laune
    arigato/lexikon.py    – Fragenfeld (Theorie-Suche)
    arigato/content.py    – Inhalte laden und prüfen
    arigato/storage.py    – Fortschritt speichern

Wie Streamlit funktioniert (wichtig zum Verstehen!):
    Bei JEDEM Klick läuft dieses Skript komplett von oben nach unten neu.
    Alles, was sich die App merken soll, liegt deshalb in st.session_state
    (ein Wörterbuch, das zwischen den Durchläufen erhalten bleibt).

Seiten (gespeichert in st.session_state.seite):
    "pfad"       – Startseite: Einführung und Lernpfad
    "uebung"     – Wort-Lektion (Lesen, Hören, Zeichenblöcke, Memory, Dialog)
    "ende"       – Auswertung einer Lektion
    "zeichen"    – Schriftzeichen lernen
    "test"       – Test im Lernpfad
    "karten"     – Karteikarten
    "memory"     – Memory-Spiel
    "wortschatz" – thematische Vokabellisten
    "lexikon"    – Fragen & Theorie
    "statistik"  – Gesamtstatistik
"""

from __future__ import annotations

import random
import sys

import streamlit as st
import streamlit.components.v1 as components

from arigato.content import ContentError
from arigato.storage import SavedData
from arigato.styles import THEMA_JS, css, nach_oben_js

# ---------------------------------------------------------------------------
# 0. Selbststart
#
# Eine Streamlit-App muss mit „streamlit run app.py“ gestartet werden. Startet
# man sie wie ein normales Python-Skript („python app.py“ – genau das macht
# PyCharm beim grünen Pfeil ▶), fehlt der Streamlit-Server, und es erscheint
# die Warnung „missing ScriptRunContext“.
# Darum prüfen wir hier: Läuft schon ein Streamlit-Server? Wenn nicht, starten
# wir ihn selbst – mit genau dieser Datei. Der Browser öffnet sich dann von allein.
# ---------------------------------------------------------------------------
if __name__ == "__main__" and not st.runtime.exists():
    from streamlit.web import cli as streamlit_cli

    sys.argv = ["streamlit", "run", __file__, *sys.argv[1:]]
    sys.exit(streamlit_cli.main())

st.set_page_config(page_title="Arigato – Japanisch lesen", page_icon="🐊", layout="centered")
# Gestaltung passend zum Farbschema (hell oder dunkel) einsetzen.
st.markdown(css(dunkel=st.context.theme.type == "dark"), unsafe_allow_html=True)
# Unsichtbares Skript: schaltet die Farben sofort um, wenn das Farbschema wechselt.
components.html(THEMA_JS, height=0)

# Die Seiten erst NACH set_page_config importieren (Streamlit verlangt, dass
# set_page_config der erste Streamlit-Befehl ist).
from seiten.anmeldung import page_anmeldung  # noqa: E402
from seiten.gemeinsam import daten  # noqa: E402
from seiten.karteikarten import page_flashcards  # noqa: E402
from seiten.lektion import page_exercise, page_summary  # noqa: E402
from seiten.lernpfad import page_path  # noqa: E402
from seiten.lexikon import page_lexikon  # noqa: E402
from seiten.memory import page_memory  # noqa: E402
from seiten.seitenleiste import seitenleiste  # noqa: E402
from seiten.statistik import page_statistics  # noqa: E402
from seiten.wortschatz import page_wortschatz  # noqa: E402
from seiten.zeichen import page_test, page_zeichen  # noqa: E402

# ---------------------------------------------------------------------------
# 1. Inhalte laden (GF-07: verständliche Meldung statt Absturz)
# ---------------------------------------------------------------------------

try:
    daten()
except ContentError as fehler:
    st.error(f"Die Lerninhalte konnten nicht geladen werden: {fehler}")
    st.stop()

# ---------------------------------------------------------------------------
# 2. Zustand anlegen
# ---------------------------------------------------------------------------

# Ohne Anmeldung gibt es nur die Anmeldeseite. Erst nach dem Anmelden liegt
# der Fortschritt des Kontos in st.session_state.saved (siehe seiten/anmeldung.py).
# (Die zweite Bedingung fängt einen alten Stand im Speicher ab, falls die App
# während der Entwicklung mit einer älteren Programmversion lief.)
if not st.session_state.get("benutzer") or not isinstance(st.session_state.get("saved"), SavedData):
    page_anmeldung()
    st.stop()

# Alle übrigen Zustandsvariablen mit Startwerten anlegen, falls sie fehlen.
# setdefault() setzt einen Wert nur, wenn es den Namen noch nicht gibt.
_STARTWERTE = {
    "seite": "pfad",
    "rng": random.Random(),
    "meldung": None,  # kurze Erfolgsmeldung, die nach st.rerun() angezeigt wird
    "intro_seite": 0,  # Seite der Einführung
    "station_fertig": None,  # Station, die gerade geschafft wurde (für die Abfrage „Wie weiter?“)
    # --- Lektion ---
    "session": None,
    "station_id": None,  # None = gemischte Wiederholung
    "plan": [],  # Ablauf der Lektion, z. B. ["lesen", "hoeren", "memory", …]
    "schritt": 0,
    "sitzung_nr": 0,  # zählt Lektionen (für eindeutige Widget-Keys)
    "pool": [],
    "task": None,
    "feedback": None,
    "hilfen": set(),  # genutzte Hilfen: {"lesehilfe", "eselsbruecke"}
    "vorher_frei": 0,
    "lektion_memory": None,
    "memory_zuege": None,
    "dialog_optionen": [],
    "dialog_ergebnis": None,
    # --- Zeichen und Tests ---
    "zeichen_station": None,  # None = freies Üben
    "zeichen_task": None,
    "zeichen_antwort": None,
    "zeichen_hilfe": False,
    "zeichen_hinweis": None,
    "zeichen_ohne_ton": False,  # Höraufgabe: „Kein Ton?“ gedrückt -> Umschrift zeigen
    "zeichen_nr": 0,
    "test_station": None,
    "test_aufgaben": [],
    "test_index": 0,
    "test_richtig": 0,
    "test_antwort": None,
    "test_nr": 0,
    # --- Karteikarten ---
    "karte": None,
    "umgedreht": False,
    "karte_ergebnis": None,
    "karte_nr": 0,
    "karte_bloecke": None,
    # --- Memory ---
    "memory": None,
    "memory_quelle": None,
    "memory_nr": 0,
    "memory_gefeiert": False,
    # --- Lexikon ---
    "lexikon_eintrag": None,
}
for _name, _wert in _STARTWERTE.items():
    st.session_state.setdefault(_name, _wert)

# ---------------------------------------------------------------------------
# 3. Seitenleiste und Meldungen
# ---------------------------------------------------------------------------

seitenleiste()

if st.session_state.saved.warnung:
    st.warning(st.session_state.saved.warnung)
if st.session_state.meldung:
    st.success(st.session_state.meldung)
    st.session_state.meldung = None  # nur einmal anzeigen

# ---------------------------------------------------------------------------
# 4. Die passende Seite anzeigen
# ---------------------------------------------------------------------------

seite = st.session_state.seite

# Nach oben springen, wenn eine neue Seite oder ein neuer Übungsschritt beginnt.
# (Sonst bliebe die alte Scroll-Position stehen und der Anfang der neuen Seite
# läge außerhalb des Bildes – er wirkte „abgeschnitten“.)
_ansicht = (
    seite,
    st.session_state.schritt,
    st.session_state.zeichen_nr,
    st.session_state.karte_nr,
    st.session_state.test_index,
)
if st.session_state.get("letzte_ansicht") != _ansicht:
    st.session_state.letzte_ansicht = _ansicht
    components.html(nach_oben_js(str(_ansicht)), height=0)

if seite == "uebung" and st.session_state.plan:
    page_exercise()
elif seite == "ende" and st.session_state.session is not None:
    page_summary()
elif seite == "zeichen":
    page_zeichen()
elif seite == "test" and st.session_state.test_aufgaben:
    page_test()
elif seite == "karten":
    page_flashcards()
elif seite == "memory":
    page_memory()
elif seite == "wortschatz":
    page_wortschatz()
elif seite == "lexikon":
    page_lexikon()
elif seite == "statistik":
    page_statistics()
else:
    page_path()

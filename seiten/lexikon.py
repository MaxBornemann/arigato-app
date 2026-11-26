"""Fragenfeld: Theorie wieder abrufen – mit Suche und Alphabet-Tabellen.

Die Suche (arigato/lexikon.py) vergleicht die Frage mit Titeln, Stichwörtern
und Texten der Einträge und zeigt die passendsten zuerst.
"""

from __future__ import annotations

import streamlit as st

from arigato.lexikon import suche
from seiten.gemeinsam import daten, sprich
from seiten.zeichen import zeichen_tabelle

ANSICHTEN = {
    "fragen": "❓ Fragen & Theorie",
    "hiragana": "あ Hiragana-Alphabet",
    "katakana": "ア Katakana-Alphabet",
    "kanji": "漢 Kanji-Liste",
}


def eintrag_zeigen(eintrag, offen: bool = False) -> None:
    with st.expander(f"**{eintrag.titel}** · {eintrag.gruppe}", expanded=offen):
        # unsafe_allow_html, damit z. B. <ruby> für Furigana funktioniert
        st.markdown(eintrag.text, unsafe_allow_html=True)


def page_lexikon() -> None:
    d, s = daten(), st.session_state
    ansicht = st.segmented_control(
        "Ansicht",
        options=list(ANSICHTEN),
        format_func=ANSICHTEN.get,
        default="fragen",
        required=True,
        key="lexikon_ansicht",
        label_visibility="collapsed",
    )
    if ansicht != "fragen":
        st.markdown(f"### {ANSICHTEN[ansicht]}")
        zeichen_tabelle(ansicht)
        return

    sprich(
        "denkt",
        "Was möchtest du wissen?",
        "Stell eine Frage oder tippe ein Stichwort, z. B. „Wann benutze ich Katakana?“, "
        "„kleines tsu“, „Uhrzeit“ oder „Notruf“.",
    )
    frage = st.text_input(
        "Deine Frage", placeholder="z. B. Warum spricht man は manchmal wa?", key="lexikon_frage"
    )

    # Aus dem Lernpfad kann ein bestimmter Eintrag direkt geöffnet werden.
    direkt = s.get("lexikon_eintrag")
    if direkt and not frage:
        eintrag = next((e for e in d.lexikon if e.id == direkt), None)
        if eintrag is not None:
            eintrag_zeigen(eintrag, offen=True)
        s.lexikon_eintrag = None

    if frage.strip():
        treffer = suche(d.lexikon, frage)
        if not treffer:
            st.info("Dazu habe ich nichts gefunden. Versuch ein anderes Stichwort.")
        for i, eintrag in enumerate(treffer):
            eintrag_zeigen(eintrag, offen=i == 0)
        return

    st.markdown("#### Alle Themen")
    gruppen: dict[str, list] = {}
    for e in d.lexikon:
        gruppen.setdefault(e.gruppe, []).append(e)
    for gruppe, eintraege in gruppen.items():
        st.markdown(f"**{gruppe}**")
        for e in eintraege:
            eintrag_zeigen(e)

    st.divider()
    if st.button("🐊 Einführung noch einmal ansehen", width="stretch"):
        s.saved.einfuehrung_gesehen = False
        s.intro_seite = 0
        s.seite = "pfad"
        st.rerun()

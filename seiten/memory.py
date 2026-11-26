"""Memory-Spiel: Wörter (Japanisch ↔ Deutsch) oder Zeichen (Zeichen ↔ Lesung/Bedeutung)."""

from __future__ import annotations

import streamlit as st

from arigato.memory import PAAR, choose_pairs, new_game
from arigato.path import unlocked_word_ids
from arigato.zeichen import auto_reihen
from seiten.gemeinsam import daten, gelernt, memory_spielfeld, save, sprich, statuses

ARTEN = {
    "woerter": "📖 Wörter",
    "hiragana": "あ Hiragana",
    "katakana": "ア Katakana",
    "kanji": "漢 Kanji",
}


def kandidaten(art: str) -> list[tuple[str, str, str]]:
    """Mögliche Paare: (Paar-ID, Text Seite a, Text Seite b)."""
    d, saved = daten(), st.session_state.saved
    if art == "woerter":
        return [
            (wid, d.words_by_id[wid].wort, d.words_by_id[wid].bedeutung)
            for wid in unlocked_word_ids(statuses())
        ]
    satz = d.saetze[art]
    # Zeichen, die man schon kennt – sonst die Reihen, die gerade dran sind.
    bekannt = [z for z in satz.alle if z.zeichen in saved.zeichen]
    zeichen = (
        bekannt if len(bekannt) >= 4 else satz.zeichen_der_reihen(auto_reihen(satz, saved.zeichen))
    )
    return [(z.zeichen, z.zeichen, z.antwort) for z in zeichen]


def page_memory() -> None:
    s = st.session_state
    sprich(
        "hallo",
        "Memory",
        "Finde die Paare! Deck zwei Karten auf – passen sie zusammen, bleiben sie offen.",
    )
    art = st.segmented_control(
        "Was möchtest du spielen?",
        options=list(ARTEN),
        format_func=ARTEN.get,
        default="woerter",
        required=True,
        key="memory_art_wahl",
    )
    paare = kandidaten(art)
    if len(paare) < 2:
        st.info(
            "Für ein Memory brauchst du mindestens 2 Paare. Lerne zuerst ein paar Zeichen oder "
            "Wörter im Lernpfad."
        )
        return

    # Neues Spiel, wenn noch keins läuft oder sich die Auswahl geändert hat.
    quelle = (art, tuple(p[0] for p in paare))
    if s.memory is None or s.memory_quelle != quelle:
        neues_spiel(paare, quelle)

    game = s.memory
    ergebnis = memory_spielfeld(game, f"seite{s.memory_nr}")
    if ergebnis is not None:
        if ergebnis == PAAR:
            gelernt()
            save()
        st.rerun()

    if game.fertig:
        if not s.memory_gefeiert:
            st.balloons()
            s.memory_gefeiert = True
        bewertung = "Super Gedächtnis!" if game.zuege <= game.paare_gesamt + 3 else "Geschafft!"
        sprich(
            "froh",
            f"すごい！ {bewertung}",
            f"Du hast alle {game.paare_gesamt} Paare in **{game.zuege} Zügen** gefunden.",
        )
    if st.button("🔀 Neues Spiel", type="primary" if game.fertig else "secondary", width="stretch"):
        neues_spiel(paare, quelle)
        st.rerun()


def neues_spiel(paare: list[tuple[str, str, str]], quelle: tuple) -> None:
    s = st.session_state
    s.memory = new_game(choose_pairs(paare, s.rng), s.rng)
    s.memory_quelle = quelle
    s.memory_nr += 1
    s.memory_gefeiert = False

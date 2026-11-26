"""Wortschatz: thematische Vokabellisten (Urlaubssituationen) mit Audio.

Man kann nach Thema, Schrift und Schwierigkeit filtern oder suchen. Ein
ausgewähltes Wort wird mit Beispielsatz, Zeichen-Zerlegung und 🔊 angezeigt.
"""

from __future__ import annotations

import streamlit as st

from arigato.content import SCHRIFT_REIHENFOLGE
from arigato.eingabe import normalisiere_deutsch
from arigato.learning import WordProgress
from arigato.render import characters_html, sentence_html, table_html, word_html
from seiten.gemeinsam import audio, daten, html, sprich, stufen_punkte, zerlegung_von

SCHWIERIGKEIT = {1: "★ leicht", 2: "★★ mittel", 3: "★★★ schwer"}


def page_wortschatz() -> None:
    d, saved = daten(), st.session_state.saved
    sprich(
        "hallo",
        "Wortschatz für deine Reise",
        f"Alle **{len(d.course.words)} Wörter** der App – sortiert nach Urlaubssituationen. "
        "Wähle unten ein Wort, um es anzuhören.",
    )

    themen = {t.id: f"{t.symbol} {t.titel}" for t in d.course.themen}
    c1, c2, c3 = st.columns(3)
    thema = c1.selectbox(
        "Thema", options=["alle", *themen], format_func=lambda t: themen.get(t, "Alle Themen")
    )
    schrift = c2.selectbox(
        "Schrift",
        options=["alle", *SCHRIFT_REIHENFOLGE],
        format_func=lambda x: "Alle" if x == "alle" else x,
    )
    stufe = c3.selectbox(
        "Schwierigkeit", options=[0, 1, 2, 3], format_func=lambda x: SCHWIERIGKEIT.get(x, "Alle")
    )
    suche = st.text_input(
        "Suchen (Deutsch, Japanisch oder Romaji)", placeholder="z. B. Bahnhof, えき, eki"
    )

    # Wörter, die im Lernpfad zu einer Situation gehören, zählen auch zum Thema.
    situation_je_wort = {}
    for station in d.course.stationen:
        if station.kapitel_id == "situationen":
            for t in d.course.themen:
                if t.titel == station.titel:
                    for wid in station.woerter:
                        situation_je_wort.setdefault(wid, set()).add(t.id)

    def passt(w) -> bool:
        if thema != "alle" and thema not in (set(w.themen) | situation_je_wort.get(w.id, set())):
            return False
        if schrift != "alle" and w.schrift != schrift:
            return False
        if stufe and w.schwierigkeit != stufe:
            return False
        if suche.strip():
            text = suche.strip().lower()
            return (
                text in w.wort
                or text in w.lesung
                or text in w.romaji.lower()
                or normalisiere_deutsch(text) in normalisiere_deutsch(w.bedeutung)
            )
        return True

    treffer = [w for w in d.course.words if passt(w)]
    st.caption(f"{len(treffer)} Wörter gefunden")
    if not treffer:
        return

    html(
        table_html(
            [
                {
                    "Japanisch": w.wort,
                    "Lesung": w.lesung,
                    "Romaji": w.romaji,
                    "Deutsch": w.bedeutung,
                    "Schrift": w.schrift,
                    "Stufe": SCHWIERIGKEIT[w.schwierigkeit].split()[0],
                    "Dein Stand": stufen_punkte(saved.fortschritt.get(w.id, WordProgress()).stufe),
                }
                for w in treffer
            ]
        )
    )

    st.markdown("#### Wort im Detail")
    wid = st.selectbox(
        "Wort auswählen",
        options=[w.id for w in treffer],
        format_func=lambda i: f"{d.words_by_id[i].wort} – {d.words_by_id[i].bedeutung}",
    )
    w = d.words_by_id[wid]
    html(
        f'<div class="wort-karte"><div>{word_html(w)}</div>'
        f"<div><i>{w.romaji}</i> · <b>{w.bedeutung}</b> · {w.schrift}</div>"
        f"{characters_html(zerlegung_von(w))}"
        f'<div style="margin-top:.6rem">{sentence_html(w, furigana=True, romaji=True)}</div>'
        f'<div class="deutsch">„{w.satz_deutsch}“</div></div>'
    )
    a1, a2 = st.columns(2)
    with a1:
        audio(w.lesung, "Wort anhören")
    with a2:
        audio(w.satz_lesung, "Satz anhören")
    if w.merkhilfe:
        st.caption(f"💡 {w.merkhilfe}")

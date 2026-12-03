"""Seitenleiste: Aligato (wächst mit dem Fortschritt), Lernstreak und Menü."""

from __future__ import annotations

from datetime import date
from html import escape

import streamlit as st

from arigato.path import WACHSTUM_NAMEN, stationen_bis_wachstum, wachstum
from arigato.render import mascot_svg, streak_html
from arigato.statistik import LAUNE_TEXTE, aktueller_streak, aligato_laune, heute_gelernt
from arigato.storage import SavedData
from seiten.gemeinsam import gehe_zu, html, save, statuses

# Menü: (Seiten-Name, Beschriftung)
NAVIGATION = [
    ("pfad", "🗺️ Lernpfad"),
    ("zeichen", "あ Zeichen lernen"),
    ("karten", "🃏 Karteikarten"),
    ("wortschatz", "📚 Wortschatz"),
    ("lexikon", "❓ Fragen & Theorie"),
    ("statistik", "📊 Statistik"),
]

# Wie groß Aligato in der Seitenleiste ist – je nach Wachstumsstufe (Ei … Reisebereit)
GROESSE_JE_STUFE = (80, 80, 95, 110, 125, 135)


def aligato_karte() -> None:
    """Aligato mit Name, Wachstumsstufe und Laune (hängt am Lernstreak)."""
    saved = st.session_state.saved
    alle = statuses()
    stufe = wachstum(alle)
    laune = aligato_laune(saved.lerntage, date.today())
    titel, text = LAUNE_TEXTE[laune]
    fehlen = stationen_bis_wachstum(alle)
    wachstum_text = (
        "Ausgewachsen und bereit für Japan! 🗾"
        if fehlen is None
        else f"Noch {fehlen} Station{'en' if fehlen != 1 else ''} bis zum nächsten Wachstum"
    )
    html(
        f'<div class="aligato-karte {laune}">'
        f"{mascot_svg(laune, GROESSE_JE_STUFE[stufe], stufe)}"
        f'<div class="aligato-name">Aligato</div>'
        f'<div class="aligato-stufe">{WACHSTUM_NAMEN[stufe]} · Stufe {stufe} von 5</div>'
        f'<div class="aligato-text"><b>{titel}</b><br>{text}</div>'
        f'<div class="aligato-wachstum">{wachstum_text}</div></div>'
    )


def seitenleiste() -> None:
    saved = st.session_state.saved
    with st.sidebar:
        aligato_karte()
        html(
            streak_html(
                aktueller_streak(saved.lerntage, date.today()),
                heute_gelernt(saved.lerntage, date.today()),
            )
        )

        if st.session_state.seite in ("uebung", "test"):
            # SCHUMMELSCHUTZ: Während Übung und Test gibt es kein Menü – man soll
            # nicht in Wortschatz oder Lexikon die Lösung nachsehen können.
            st.markdown("### Übung läuft")
            st.caption("Menü und Nachschlagen sind während der Übung ausgeblendet.")
            if st.button("Übung abbrechen", width="stretch"):
                gehe_zu("pfad")
            return

        aktive = "pfad" if st.session_state.seite == "ende" else st.session_state.seite
        for seiten_name, beschriftung in NAVIGATION:
            if st.button(
                beschriftung,
                key=f"nav_{seiten_name}",
                width="stretch",
                type="primary" if seiten_name == aktive else "secondary",
            ):
                if seiten_name == "zeichen":
                    st.session_state.zeichen_station = None  # freies Üben, nicht Lernpfad
                gehe_zu(seiten_name)

        st.divider()
        konto_bereich()


def konto_bereich() -> None:
    """Angemeldetes Konto, Abmelden und Fortschritt zurücksetzen."""
    s = st.session_state
    html(f'<div class="benutzer-zeile">👤 Angemeldet als <b>{escape(s.benutzer)}</b></div>')
    if st.button("Abmelden", width="stretch", key="abmelden"):
        s.clear()  # alles vergessen – der Fortschritt ist ja gespeichert
        st.rerun()
    with st.expander("Fortschritt zurücksetzen"):
        sicher = st.checkbox("Ja, ich möchte meinen ganzen Fortschritt löschen")
        if st.button("Zurücksetzen", disabled=not sicher):
            name = s.benutzer
            s.clear()
            s.benutzer = name
            s.saved = SavedData()
            save()  # das leere Datenpaket für dieses Konto speichern
            st.rerun()

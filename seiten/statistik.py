"""Gesamtstatistik: Lernstreak, Lernpfad, Wörter, Schriftzeichen, Karteikarten, Aktivität."""

from __future__ import annotations

from datetime import date

import streamlit as st

from arigato.flashcards import ANZAHL_FAECHER
from arigato.learning import STUFEN_NAMEN
from arigato.path import FREISCHALT_STUFE, WACHSTUM_NAMEN, wachstum
from arigato.render import bars_html, table_html
from arigato.statistik import (
    aktivitaet,
    aktueller_streak,
    berechne_statistik,
    heute_gelernt,
    laengster_streak,
)
from arigato.zeichen import status_counts
from seiten.gemeinsam import daten, html, sprich, statuses, stufen_punkte


def tage_text(anzahl: int) -> str:
    """„1 Tag“ oder „3 Tage“ – richtige Einzahl/Mehrzahl."""
    return f"{anzahl} Tag" if anzahl == 1 else f"{anzahl} Tage"


def page_statistics() -> None:
    d, saved = daten(), st.session_state.saved
    heute = date.today()
    stat = berechne_statistik(d.course.words, saved.fortschritt)
    alle = statuses()
    geschafft = sum(1 for x in alle if x.abgeschlossen)
    stufe = wachstum(alle)

    sprich(
        "froh" if geschafft else "hallo",
        "Deine Statistik",
        f"Du hast **{geschafft} von {len(alle)} Stationen** geschafft und an "
        f"**{len(saved.lerntage)} {'Tag' if len(saved.lerntage) == 1 else 'Tagen'}** gelernt. "
        f"Aligato ist gerade: **{WACHSTUM_NAMEN[stufe]}**.",
    )

    st.markdown("#### 🔥 Lernstreak")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Streak aktuell", tage_text(aktueller_streak(saved.lerntage, heute)), border=True)
    s2.metric("Längster Streak", tage_text(laengster_streak(saved.lerntage)), border=True)
    s3.metric("Lerntage gesamt", len(saved.lerntage), border=True)
    s4.metric(
        "Heute gelernt?",
        "Ja ✓" if heute_gelernt(saved.lerntage, heute) else "Noch nicht",
        border=True,
    )

    st.markdown("#### 🗺️ Lernpfad")
    st.progress(geschafft / len(alle), text=f"{geschafft} von {len(alle)} Stationen geschafft")
    html(
        bars_html(
            [
                (
                    f"{k.symbol} {k.titel.split(' – ')[0]}",
                    sum(1 for x in alle if x.station.kapitel_id == k.id and x.abgeschlossen),
                )
                for k in d.course.kapitel
            ]
        )
    )
    st.caption("Balken = geschaffte Stationen je Kapitel.")

    st.markdown("#### あ Schriftzeichen")
    zeilen = []
    for satz in d.saetze.values():
        z = status_counts(satz.alle, saved.zeichen)
        zeilen.append(
            {
                "Schrift": satz.titel,
                "Zeichen": len(satz.alle),
                "Sicher": z["sicher"],
                "Im Lernen": z["lernen"],
                "Neu": z["neu"],
            }
        )
    html(table_html(zeilen))

    st.markdown("#### 📖 Wörter")
    w1, w2, w3, w4 = st.columns(4)
    w1.metric("Begonnen", f"{stat.begonnen}/{stat.woerter_gesamt}", border=True)
    w2.metric(
        "Sicher",
        stat.sicher,
        help=f"Mindestens Stufe {FREISCHALT_STUFE} „{STUFEN_NAMEN[FREISCHALT_STUFE]}“",
        border=True,
    )
    w3.metric("Gemeistert", stat.gemeistert, help="Höchste Stufe „Selbst eingeben“", border=True)
    w4.metric(
        "Trefferquote",
        f"{stat.trefferquote:.0%}" if stat.antworten else "–",
        help=f"{stat.richtig} von {stat.antworten} Antworten richtig",
        border=True,
    )
    stufen_daten = [("Noch neu", stat.woerter_gesamt - stat.begonnen)]
    stufen_daten += [(f"{s} · {STUFEN_NAMEN[s]}", n) for s, n in stat.stufen.items()]
    st.markdown("**Wie viele Wörter sind auf welcher Hilfestufe?**")
    html(bars_html(stufen_daten))

    st.markdown("**Fortschritt je Schrift**")
    html(
        table_html(
            [
                {
                    "Schrift": x.schrift,
                    "Wörter": x.gesamt,
                    "Begonnen": x.begonnen,
                    "Sicher": x.sicher,
                    "Gemeistert": x.gemeistert,
                }
                for x in stat.pro_schrift
            ]
        )
    )

    if stat.schwierigste:
        st.markdown("**Deine schwierigsten Wörter** (die meisten Fehler)")
        html(
            table_html(
                [
                    {
                        "Wort": d.words_by_id[wid].wort,
                        "Bedeutung": d.words_by_id[wid].bedeutung,
                        "Fehler": fehler,
                        "Hilfestufe jetzt": stufen_punkte(saved.fortschritt[wid].stufe),
                    }
                    for wid, fehler in stat.schwierigste
                ]
            )
        )

    st.markdown("#### 🃏 Karteikarten")
    karten = saved.karteikarten
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Noch nie geübt", sum(1 for w in d.course.words if w.id not in karten), border=True)
    for spalte, fach in zip((k2, k3, k4), range(1, ANZAHL_FAECHER + 1), strict=True):
        spalte.metric(f"Fach {fach}", sum(1 for f in karten.values() if f == fach), border=True)

    st.markdown("#### 📅 Aktivität")
    tage = aktivitaet(saved.versuche, heute)
    if not tage:
        st.caption("Noch keine Aktivität – sobald du die erste Aufgabe löst, erscheint sie hier.")
        return
    # "2026-11-26" -> "26.11." (deutsches Datumsformat)
    html(bars_html([(f"{t[8:10]}.{t[5:7]}.", n) for t, n in tage], farbe="var(--rot)"))
    st.caption(
        "Antworten pro Tag seit deinem ersten Lerntag (höchstens die letzten 14 Tage). "
        "Gezählt werden Lektionen, Karteikarten, Zeichen und Dialoge."
    )

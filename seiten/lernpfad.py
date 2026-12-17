"""Startseite: Einführung (beim ersten Start) und der Lernpfad (GF-01)."""

from __future__ import annotations

import streamlit as st

from arigato.content import STATION_TEST, STATION_WOERTER, STATION_ZEICHEN
from arigato.path import FREISCHALT_STUFE, current_station, unlocked_word_ids
from arigato.render import mascot_svg, path_node_html
from seiten.gemeinsam import aligato_wachstum, daten, gehe_zu, html, save, sprich, statuses
from seiten.lektion import start_lektion
from seiten.zeichen import start_test, start_zeichen_station

# ---------------------------------------------------------------------------
# Einführung: die drei Schriften – BEVOR man die ersten Schritte macht
# ---------------------------------------------------------------------------

EINFUEHRUNG = [
    (
        "hallo",
        "やあ！ Ich bin Aligato!",
        "Ich bin ein Alligator – und ありがとう (*arigatou*, „danke“) klingt fast wie "
        "mein Name. Ich begleite dich bis zu deinem Japan-Urlaub. Am Anfang bin ich noch "
        "ein **Ei** – mit jeder geschafften Station wachse ich ein Stück.",
    ),
    (
        "denkt",
        "Japanisch hat drei Schriften",
        "Sie werden **gemischt** – oft in einem einzigen Satz. Keine Sorge: Wir lernen sie "
        "nacheinander.",
    ),
    (
        "froh",
        "Wann benutzt man welche Schrift?",
        "Hiragana für Grammatik und japanische Wörter, Katakana für Fremdwörter, Kanji für "
        "Wörter mit Bedeutung. Auf Schildern und Speisekarten siehst du alle drei.",
    ),
    (
        "hallo",
        "So lernst du mit mir",
        "Dein Lernpfad beginnt mit den **46 Hiragana-Grundzeichen**. Danach liest du erste "
        "Wörter, lernst Katakana und Kanji – und zum Schluss Alltagssituationen wie "
        "Restaurant, Hotel und Bahnhof. Lerne jeden Tag ein bisschen, sonst werde ich krank! "
        "Alles kannst du jederzeit unter **„❓ Fragen & Theorie“** nachlesen.",
    ),
]


def einfuehrung() -> None:
    """Mehrseitige Einführung beim allerersten Start."""
    seite = st.session_state.intro_seite
    stimmung, titel, text = EINFUEHRUNG[seite]
    st.progress((seite + 1) / len(EINFUEHRUNG), text=f"Einführung {seite + 1} von 4")
    sprich(stimmung, titel, text)

    if seite == 1:
        html(
            '<div class="schrift-vergleich">'
            '<div class="schrift-box"><div class="gross s-hira">ありがとう</div>'
            "<b>Hiragana</b><small>Grundschrift, rund. Für Grammatik und japanische "
            "Wörter. 46 Zeichen.</small></div>"
            '<div class="schrift-box"><div class="gross s-kata">コーヒー</div>'
            "<b>Katakana</b><small>Eckig. Für Fremdwörter, Namen und Länder. "
            "46 Zeichen, gleiche Laute.</small></div>"
            '<div class="schrift-box"><div class="gross s-kanji">駅</div>'
            "<b>Kanji</b><small>Zeichen mit Bedeutung (駅 = Bahnhof). Aus China, "
            "viele tausend.</small></div></div>"
        )
    if seite == 2:
        html(
            '<div class="beispiel-satz" lang="ja"><span class="s-kanji">私</span>'
            '<span class="s-hira">は</span><span class="s-kata">コーヒー</span>'
            '<span class="s-hira">を</span><span class="s-kanji">飲</span>'
            '<span class="s-hira">みます。</span></div>'
        )
        st.markdown(
            "„Ich trinke Kaffee.“ – <span class='s-kanji'>**Kanji**</span> für *ich* und "
            "*trinken*, <span class='s-kata'>**Katakana**</span> für das Fremdwort *Kaffee*, "
            "<span class='s-hira'>**Hiragana**</span> für Grammatik (は, を) und die Verbendung "
            "(みます).",
            unsafe_allow_html=True,
        )
        st.markdown(
            "| Wo im Urlaub? | Meist in … |\n|---|---|\n"
            "| Bahnhof, Ausgänge, Toiletten | Kanji (駅, 出口, 男/女) |\n"
            "| Speisekarte | Kanji + Katakana (牛肉, ラーメン, ビール) |\n"
            "| Läden, Werbung | viel Katakana (セール, コンビニ) |\n"
            "| Kinderbücher, Lesehilfen | Hiragana |"
        )

    c1, c2 = st.columns(2)
    if seite > 0 and c1.button("← Zurück", width="stretch"):
        st.session_state.intro_seite -= 1
        st.rerun()
    if seite < len(EINFUEHRUNG) - 1:
        if c2.button("Weiter →", type="primary", width="stretch"):
            st.session_state.intro_seite += 1
            st.rerun()
    elif c2.button("Los geht's! 🐊", type="primary", width="stretch"):
        st.session_state.saved.einfuehrung_gesehen = True
        save()
        st.rerun()


# ---------------------------------------------------------------------------
# Lernpfad
# ---------------------------------------------------------------------------


def station_starten(station_id: str) -> None:
    """Öffnet eine Station – je nach Typ eine andere Seite."""
    station = daten().stations_by_id[station_id]
    if station.typ == STATION_WOERTER:
        start_lektion(station_id)
    elif station.typ == STATION_ZEICHEN:
        start_zeichen_station(station_id)
    else:
        start_test(station_id)
    st.rerun()


def page_path() -> None:
    if not st.session_state.saved.einfuehrung_gesehen:
        einfuehrung()
        return

    html(
        f'<div class="hero">{mascot_svg("hallo", 140, aligato_wachstum())}<div>'
        "<h1>Ari<span>gato</span></h1>"
        "<p>Japanisch lesen lernen – mit Aligato, dem Alligator.<br>"
        "Für deinen Japan-Urlaub: Schilder, Speisekarten und Fahrpläne verstehen.</p>"
        "</div></div>"
    )

    alle = statuses()
    aktuell = current_station(alle)
    d = daten()
    if aktuell is None:
        sprich(
            "froh",
            "すごい！ Alles geschafft – Aligato ist reisebereit!",
            "Du hast den ganzen Lernpfad geschafft. Halte dein Wissen mit der gemischten "
            "Wiederholung, den Karteikarten und Memory frisch. いってらっしゃい – gute Reise!",
        )
    else:
        art = {
            STATION_ZEICHEN: "Neue Schriftzeichen",
            STATION_TEST: "Ein kurzer Test",
            STATION_WOERTER: "Eine Wort-Lektion",
        }[aktuell.station.typ]
        neu = f" **{aktuell.neu} davon sind neu für dich.**" if aktuell.neu else ""
        sprich(
            "hallo",
            "やあ！ Weiter geht's!",
            f"{art} wartet: **{aktuell.station.titel}**.{neu}",
        )
        if st.button(
            f"▶ {aktuell.station.symbol} {aktuell.station.titel} starten",
            type="primary",
            width="stretch",
            key="weiter_station",
        ):
            station_starten(aktuell.station.id)

    with st.expander("ℹ️ Wie funktioniert der Lernpfad?"):
        st.markdown(
            "- Die Stationen werden **nacheinander** freigeschaltet.\n"
            "- **Zeichen-Stationen** (あ, カ, 漢): Du lernst neue Zeichen-Reihen. Die alten "
            "Reihen werden dabei weiter abgefragt. Geschafft, wenn mindestens 80 % der "
            "neuen Zeichen sicher sind (z. B. 4 von 5).\n"
            "- **Tests** 📝: 10 Fragen über alle bisherigen Reihen – ab 8 richtigen bestanden.\n"
            "- **Wort-Lektionen**: Lesen, Hören, Zeichenblöcke und Memory wechseln sich ab, "
            "am Ende kommt ein Dialog. Geschafft, wenn alle Wörter mindestens "
            f"Hilfestufe {FREISCHALT_STUFE} „Auf Abruf“ haben.\n"
            "- Mehr dazu unter **„❓ Fragen & Theorie“**."
        )

    # Ein Abschnitt je Kapitel. Das aktuelle Kapitel ist aufgeklappt.
    status_je_id = {s.station.id: s for s in alle}
    aktuelles_kapitel = aktuell.station.kapitel_id if aktuell else None
    for kapitel in d.course.kapitel:
        im_kapitel = [status_je_id[s.id] for s in kapitel.stationen]
        geschafft = sum(1 for s in im_kapitel if s.abgeschlossen)
        html(
            f'<div class="kapitel-kopf"><div class="kapitel-symbol">{kapitel.symbol}</div>'
            f'<div><div class="kapitel-titel">{kapitel.titel}</div>'
            f'<div class="kapitel-text">{kapitel.beschreibung} · '
            f"{geschafft}/{len(im_kapitel)} Stationen geschafft</div></div></div>"
        )
        with st.expander("Stationen anzeigen", expanded=kapitel.id == aktuelles_kapitel):
            if kapitel.lexikon and st.button(
                "📖 Theorie zu diesem Kapitel", key=f"lex_{kapitel.id}"
            ):
                st.session_state.lexikon_eintrag = kapitel.lexikon
                gehe_zu("lexikon")
            for nummer, status in enumerate(im_kapitel, start=1):
                station_zeile(status, nummer)

    st.write("")
    # „Gemischt üben“ braucht freigeschaltete Wörter. Vorher ist der Knopf
    # ausgegraut, und ein Satz darunter erklärt, warum.
    hat_woerter = bool(unlocked_word_ids(alle))
    c1, c2, c3 = st.columns(3)
    if c1.button(
        "🔀 Gemischt üben",
        width="stretch",
        disabled=not hat_woerter,
        help="Alle freigeschalteten Wörter gemischt üben."
        if hat_woerter
        else "Wird frei, sobald die ersten Wörter im Lernpfad freigeschaltet sind.",
    ):
        if start_lektion(None):
            st.rerun()
        else:  # Sicherheitsnetz, falls der Knopf doch gedrückt werden konnte
            st.info("Es sind noch keine Wörter freigeschaltet.")
    if c2.button("🃏 Karteikarten", width="stretch", key="zu_karten"):
        gehe_zu("karten")
    if c3.button("🧩 Memory", width="stretch", key="zu_memory"):
        gehe_zu("memory")
    if not hat_woerter:
        st.caption(
            "🔀 „Gemischt üben“ wiederholt Wörter. Der Knopf wird frei, sobald im Lernpfad "
            "die erste Wort-Station erreicht ist."
        )


def station_zeile(status, nummer: int) -> None:
    """Eine Station im Pfad: Knoten, Titel, Fortschritt und Knopf."""
    station = status.station
    if status.abgeschlossen:
        zustand, knopf = "fertig", "Wiederholen"
    elif status.freigeschaltet:
        zustand, knopf = "aktiv", "Los geht's →"
    else:
        zustand, knopf = "gesperrt", "Gesperrt"

    if station.typ == STATION_WOERTER:
        fortschritt = f"{status.erledigt}/{status.gesamt} Wörter sicher"
    elif station.typ == STATION_ZEICHEN:
        fortschritt = f"{status.erledigt}/{status.gesamt} Zeichen sicher"
    else:
        fortschritt = "bestanden ✓" if status.abgeschlossen else "noch nicht bestanden"

    neu = ""
    if status.freigeschaltet and status.neu:
        neu = f' <span class="pfad-neu">✨ {status.neu} neu</span>'

    spalten = [1, 3.2, 1.6]
    c_knoten, c_text, c_knopf = st.columns(spalten, vertical_alignment="center")
    c_knoten.markdown(
        path_node_html(station.symbol, zustand, f"Station {nummer}"), unsafe_allow_html=True
    )
    with c_text:
        html(f'<div class="pfad-titel">{station.titel}{neu}</div>')
        st.progress(status.anteil, text=fortschritt)
    if c_knopf.button(
        knopf,
        key=f"station_{station.id}",
        disabled=not status.freigeschaltet,
        width="stretch",
        type="primary" if zustand == "aktiv" else "secondary",
    ):
        station_starten(station.id)

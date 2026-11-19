"""Arigato – Japanisch lesen mit Ari (Streamlit-Oberfläche).

Starten mit:  streamlit run app.py

Diese Datei kümmert sich NUR um Anzeige und Klicks. Die Regeln stehen in:
    arigato/learning.py    – Hilfestufen, Auswertung, Feedback, Wiederholung
    arigato/path.py        – Lernpfad: welche Lektion ist freigeschaltet?
    arigato/flashcards.py  – Karteikarten (Lernkartei mit 3 Fächern)
    arigato/content.py     – Inhalte laden und prüfen
    arigato/storage.py     – Fortschritt speichern
(Trennung der Aufgaben, CQ-02)

Wie Streamlit funktioniert (wichtig zum Verstehen!):
    Bei JEDEM Klick läuft dieses Skript komplett von oben nach unten neu.
    Alles, was sich die App merken soll, liegt deshalb in st.session_state
    (ein Wörterbuch, das zwischen den Durchläufen erhalten bleibt).

Seiten der App (gespeichert in state.seite):
    "pfad"    – Startseite mit Lernpfad
    "uebung"  – Leseübung
    "ende"    – Auswertung einer Sitzung
    "karten"  – Karteikarten
"""

from __future__ import annotations

import random
from pathlib import Path

import streamlit as st

from arigato.config import load_settings
from arigato.content import ContentError, Course, Word, load_course
from arigato.flashcards import box_counts, box_of, next_card, rate_card
from arigato.learning import (
    MAX_STUFE,
    STUFEN_NAMEN,
    Ergebnis,
    Session,
    WordProgress,
    aids_for_level,
    apply_answer,
    build_feedback,
    choose_next_task,
    classify_answer,
)
from arigato.path import FREISCHALT_STUFE, current_lesson, lesson_statuses, unlocked_word_ids
from arigato.render import (
    characters_html,
    flashcard_html,
    mascot_svg,
    path_node_html,
    sentence_html,
    speech_html,
)
from arigato.storage import load_progress, log_attempt, reset_progress, save_progress
from arigato.styles import CSS

st.set_page_config(page_title="Arigato – Japanisch lesen", page_icon="🐊", layout="centered")
st.markdown(CSS, unsafe_allow_html=True)

settings = load_settings()


# ---------------------------------------------------------------------------
# 1. Inhalte und Fortschritt laden
# ---------------------------------------------------------------------------


@st.cache_resource
def get_course(pfad: str) -> Course:
    """Lädt die Inhalte nur EINMAL (Cache) statt bei jedem Klick."""
    return load_course(Path(pfad))


try:
    COURSE = get_course(str(settings.inhalte_pfad))
except ContentError as fehler:
    # GF-07: verständliche Meldung statt Absturz
    st.error(f"Die Lerninhalte konnten nicht geladen werden: {fehler}")
    st.stop()

ALLE_WOERTER = list(COURSE.words)
WORDS_BY_ID = {w.id: w for w in ALLE_WOERTER}
LESSONS_BY_ID = {lesson.id: lesson for lesson in COURSE.lessons}

# Beim allerersten Durchlauf legen wir alle Zustandsvariablen an.
if "saved" not in st.session_state:
    st.session_state.saved = load_progress(settings.fortschritt_pfad)
    st.session_state.seite = "pfad"
    st.session_state.rng = random.Random()
    # --- Leseübung ---
    st.session_state.session = None  # aktuelle Session
    st.session_state.sitzung_nr = 0  # zählt Sitzungen (für eindeutige Widget-Keys)
    st.session_state.pool = []  # Wort-IDs, aus denen geübt wird
    st.session_state.task = None  # aktuelle Aufgabe
    st.session_state.feedback = None  # Rückmeldung zur aktuellen Aufgabe
    st.session_state.hilfen = set()  # genutzte Hilfen: {"lesehilfe", "eselsbruecke"}
    st.session_state.vorher_frei = 0  # freigeschaltete Lektionen vor der Sitzung
    # --- Karteikarten ---
    st.session_state.karte = None  # Wort-ID der aktuellen Karte
    st.session_state.umgedreht = False

state = st.session_state  # kürzerer Name


def statuses():
    """Aktueller Zustand des Lernpfads (wird aus dem Fortschritt berechnet)."""
    return lesson_statuses(COURSE.lessons, state.saved.fortschritt)


def save() -> None:
    """Speichert den Fortschritt; merkt sich eine Warnung, falls es scheitert."""
    try:
        save_progress(settings.fortschritt_pfad, state.saved)
    except OSError as fehler:
        # Nach st.rerun() wäre eine direkte Meldung weg – daher merken wir sie uns.
        state.saved.warnung = f"Dein Fortschritt konnte nicht gespeichert werden: {fehler}"


def stufen_punkte(stufe: int) -> str:
    """Zeigt die Hilfestufe als Punkte: ●●○ = Stufe 2 von 3."""
    return "●" * stufe + "○" * (MAX_STUFE - stufe)


# ---------------------------------------------------------------------------
# 2. Abläufe der Leseübung (werden von Knöpfen aufgerufen)
# ---------------------------------------------------------------------------


def start_session(lektion_id: str | None) -> None:
    """Startet eine frische Übungssitzung.

    Args:
        lektion_id: ID einer Lektion – oder None für die gemischte
            Wiederholung aller freigeschalteten Wörter.
    """
    if lektion_id is None:
        state.pool = unlocked_word_ids(statuses())
        laenge = settings.sitzungslaenge
    else:
        state.pool = list(LESSONS_BY_ID[lektion_id].woerter)
        # Eine Lektion hat nur wenige Wörter: höchstens 2 Aufgaben pro Wort,
        # sonst wird es langweilig.
        laenge = min(settings.sitzungslaenge, 2 * len(state.pool))

    state.vorher_frei = sum(1 for s in statuses() if s.freigeschaltet)
    state.session = Session(laenge=laenge, lektion_id=lektion_id)
    state.sitzung_nr += 1
    state.seite = "uebung"
    next_task()


def next_task() -> None:
    """Holt die nächste Aufgabe oder wechselt zur Zusammenfassung."""
    state.feedback = None
    state.hilfen = set()
    if state.session.fertig:
        state.seite = "ende"
        state.task = None
        return
    pool_woerter = [WORDS_BY_ID[wid] for wid in state.pool]
    state.task = choose_next_task(
        state.session, pool_woerter, state.saved.fortschritt, state.rng, alle_woerter=ALLE_WOERTER
    )


def handle_answer(auswahl: int | None, weiss_nicht: bool = False) -> None:
    """Wertet eine Antwort aus, aktualisiert den Fortschritt und speichert."""
    task = state.task
    word = WORDS_BY_ID[task.word_id]
    # Jede genutzte Hilfe (Lesehilfe ODER Eselsbrücke) zählt als Hilfe.
    hilfe_genutzt = bool(state.hilfen)
    ergebnis = classify_answer(task, auswahl, hilfe_genutzt, weiss_nicht)
    feedback = build_feedback(task, word, ergebnis, auswahl)
    state.feedback = feedback

    if not feedback.zaehlt:
        return  # leere/ungültige Eingabe: nichts speichern, nochmal versuchen

    apply_answer(state.session, state.saved.fortschritt, task, feedback)
    log_attempt(state.saved, task.word_id, ergebnis.value, feedback.stufe_neu)
    save()


# ---------------------------------------------------------------------------
# 3. Seitenleiste
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown(mascot_svg("hallo", 90), unsafe_allow_html=True)

    if state.seite == "uebung":
        # SCHUMMELSCHUTZ: Während der Übung zeigen wir KEINE Wortliste mit
        # Bedeutungen. Sonst könnte man links nachsehen, und die App würde
        # trotzdem „ohne Hilfe“ werten – die Hilfestufen wären dann falsch.
        st.markdown("### Übung läuft")
        st.caption(
            "Die Wortliste ist während der Übung ausgeblendet, "
            "damit du die Bedeutungen nicht nachsehen kannst."
        )
        if st.button("Übung abbrechen", width="stretch"):
            state.seite = "pfad"
            st.rerun()
    else:
        if st.button(
            "🗺️ Lernpfad",
            width="stretch",
            type="primary" if state.seite != "karten" else "secondary",
        ):
            state.seite = "pfad"
            st.rerun()
        if st.button(
            "🃏 Karteikarten",
            width="stretch",
            type="primary" if state.seite == "karten" else "secondary",
        ):
            state.seite = "karten"
            st.rerun()

        st.markdown("### Dein Fortschritt")
        st.caption("● = eine Lesehilfe weniger. ●●● = du liest das Wort ohne Hilfe.")
        for status in statuses():
            lesson = status.lesson
            schloss = "" if status.freigeschaltet else " 🔒"
            st.markdown(f"**{lesson.symbol} {lesson.titel}**{schloss}")
            html = []
            for wid in lesson.woerter:
                w = WORDS_BY_ID[wid]
                stufe = state.saved.fortschritt.get(wid, WordProgress()).stufe
                # Gesperrte Lektionen verraten noch keine Bedeutungen.
                bedeutung = w.bedeutung if status.freigeschaltet else "?"
                html.append(
                    f'<div class="fortschritt-zeile"><span><span class="jp">{w.wort}</span> '
                    f"· {bedeutung}</span><span class='punkte'>{stufen_punkte(stufe)}</span></div>"
                )
            st.markdown("".join(html), unsafe_allow_html=True)

        st.divider()
        with st.expander("Fortschritt zurücksetzen"):
            sicher = st.checkbox("Ja, ich möchte alles löschen")
            if st.button("Zurücksetzen", disabled=not sicher):
                reset_progress(settings.fortschritt_pfad)
                st.session_state.clear()
                st.rerun()

if state.saved.warnung:
    st.warning(state.saved.warnung)


# ---------------------------------------------------------------------------
# 4. Seite: Lernpfad (Startseite, GF-01)
# ---------------------------------------------------------------------------


def page_path() -> None:
    st.markdown(
        f'<div class="hero">{mascot_svg("hallo", 140)}<div>'
        "<h1>Ari<span>gato</span></h1>"
        "<p>Japanisch lesen lernen – mit Ari, dem Alligator.<br>"
        "ありがとう klingt wie „Alligator“ – und heißt danke!</p></div></div>",
        unsafe_allow_html=True,
    )

    with st.expander("ℹ️ Für wen ist die App und wie funktioniert sie?"):
        st.markdown(
            "**Für wen?** Für echte Anfänger*innen ohne Japanischkenntnisse.\n\n"
            "**Lernziel:** Du erkennst 12 Alltagswörter in Kanji, Hiragana und Katakana "
            "in kurzen Sätzen – mit immer weniger Lesehilfe.\n\n"
            "**So geht's:** Lies den Satz und wähle die Bedeutung des **rot markierten** "
            "Wortes.\n\n"
            "**Hilfestufen je Wort**\n\n"
            "| Stufe | Was du siehst |\n|---|---|\n"
            "| ○○○ Volle Hilfe | Furigana (みず über 水) und Romaji (*mizu*) |\n"
            "| ●○○ Furigana | nur noch Furigana |\n"
            "| ●●○ Auf Abruf | keine Hilfe – aber ein Knopf „Lesehilfe zeigen“ |\n"
            "| ●●● Ohne Hilfe | du liest das Wort ganz allein |\n\n"
            "Richtig **ohne** Hilfe → eine Stufe weiter. Richtig **mit** Lesehilfe oder "
            "Eselsbrücke → Stufe bleibt. Falsch → eine Stufe zurück, und das Wort kommt "
            "kurz danach noch einmal.\n\n"
            f"**Lernpfad:** Die nächste Lektion öffnet sich, wenn alle Wörter der "
            f"aktuellen Lektion mindestens auf {stufen_punkte(FREISCHALT_STUFE)} "
            f"„{STUFEN_NAMEN[FREISCHALT_STUFE]}“ sind."
        )

    alle = statuses()
    aktuell = current_lesson(alle)
    if aktuell is None:
        st.markdown(
            speech_html(
                "froh",
                "すごい！ Alles geschafft!",
                "Du hast alle Lektionen abgeschlossen. Halte dein Wissen mit "
                "der gemischten Wiederholung oder den Karteikarten frisch.",
            ),
            unsafe_allow_html=True,
        )
    else:
        nr = alle.index(aktuell) + 1
        st.markdown(
            speech_html(
                "hallo",
                "やあ！ Hallo!",
                f"Weiter geht's mit **Lektion {nr}: {aktuell.lesson.titel}**. "
                f"{aktuell.sicher} von {aktuell.gesamt} Wörtern sitzen schon.",
            ),
            unsafe_allow_html=True,
        )

    st.markdown("#### Dein Lernpfad")
    for i, status in enumerate(alle):
        if status.abgeschlossen:
            zustand, knopf = "fertig", "Wiederholen"
        elif status.freigeschaltet:
            zustand, knopf = "aktiv", "Los geht's →"
        else:
            zustand, knopf = "gesperrt", "Gesperrt"

        spalten = [1, 3.2, 1.6]
        if i > 0:
            # Verbindungslinie zwischen zwei Knoten (in der Knoten-Spalte zentriert)
            st.columns(spalten)[0].markdown(
                '<div class="pfad-linie"></div>', unsafe_allow_html=True
            )
        c_knoten, c_text, c_knopf = st.columns(spalten, vertical_alignment="center")
        c_knoten.markdown(
            path_node_html(status.lesson.symbol, zustand, i + 1), unsafe_allow_html=True
        )
        with c_text:
            st.markdown(
                f'<div class="pfad-titel">{status.lesson.titel}</div>'
                f'<div class="pfad-text">{status.lesson.beschreibung}</div>',
                unsafe_allow_html=True,
            )
            st.progress(status.anteil, text=f"{status.sicher}/{status.gesamt} Wörter sicher")
        if c_knopf.button(
            knopf,
            key=f"lektion_{status.lesson.id}",
            disabled=not status.freigeschaltet,
            width="stretch",
            type="primary" if zustand == "aktiv" else "secondary",
        ):
            start_session(status.lesson.id)
            st.rerun()

    st.write("")
    c1, c2 = st.columns(2)
    if c1.button(
        "🔀 Gemischte Wiederholung",
        width="stretch",
        help="Übt alle Wörter aus freigeschalteten Lektionen, schwierige zuerst.",
    ):
        start_session(None)
        st.rerun()
    if c2.button("🃏 Karteikarten", width="stretch", key="zu_karten"):
        state.seite = "karten"
        st.rerun()


# ---------------------------------------------------------------------------
# 5. Seite: Leseübung (GF-02 bis GF-05)
# ---------------------------------------------------------------------------


def page_exercise() -> None:
    session, task, feedback = state.session, state.task, state.feedback
    word = WORDS_BY_ID[task.word_id]

    # Fortschrittsbalken oben
    beantwortet = feedback is not None and feedback.zaehlt
    nummer = min(session.erledigt + (0 if beantwortet else 1), session.laenge)
    st.progress(nummer / session.laenge, text=f"Aufgabe {nummer} von {session.laenge}")

    aids = aids_for_level(task.stufe)
    lesehilfe = "lesehilfe" in state.hilfen
    # Nach der Antwort zeigen wir immer alle Hilfen (Lernmoment!).
    zeige_furigana = aids.furigana or lesehilfe or beantwortet
    zeige_romaji = aids.romaji or lesehilfe or beantwortet

    titel = LESSONS_BY_ID[session.lektion_id].titel if session.lektion_id else "Gemischt"
    badges = f'<span class="badge">{titel}</span>'
    badges += f'<span class="badge">{word.schrift}</span>'
    badges += f'<span class="badge">Hilfe: {STUFEN_NAMEN[task.stufe]}</span>'
    if task.ist_wiederholung:
        badges += '<span class="badge rot">Wiederholung</span>'

    # Nach der Antwort: Übersetzung und Zeichen-Zerlegung zeigen.
    extra = ""
    if beantwortet:
        extra = f'<div class="deutsch">„{word.satz_deutsch}“</div>{characters_html(word)}'
    st.markdown(
        f'<div class="aufgabe"><div class="badges">{badges}</div>'
        f"{sentence_html(word, zeige_furigana, zeige_romaji)}{extra}"
        '<div class="frage">Was bedeutet das markierte Wort?</div></div>',
        unsafe_allow_html=True,
    )

    if beantwortet:
        st.markdown(
            speech_html(feedback.stimmung, feedback.titel, feedback.text), unsafe_allow_html=True
        )
        knopf = "Zur Auswertung →" if session.fertig else "Weiter →"
        if st.button(knopf, type="primary", width="stretch"):
            next_task()
            st.rerun()
        return

    # Der key enthält Sitzungs- und Aufgabennummer -> jede Aufgabe startet leer.
    auswahl = st.radio(
        "Antwort",
        options=range(len(task.optionen)),
        format_func=lambda i: task.optionen[i],
        index=None,
        key=f"antwort_{state.sitzung_nr}_{session.erledigt}",
        label_visibility="collapsed",
    )

    c1, c2 = st.columns(2)
    if c1.button("Prüfen ✓", type="primary", width="stretch"):
        handle_answer(auswahl)
        st.rerun()
    if c2.button("Weiß ich nicht", width="stretch"):
        handle_answer(None, weiss_nicht=True)
        st.rerun()

    # Hilfe-Knöpfe: Jede genutzte Hilfe verhindert den Stufenaufstieg.
    h1, h2 = st.columns(2)
    if aids.on_demand and h1.button("👀 Lesehilfe zeigen", width="stretch", disabled=lesehilfe):
        state.hilfen.add("lesehilfe")
        st.rerun()
    esel_offen = "eselsbruecke" in state.hilfen
    if h2.button("💡 Eselsbrücke", width="stretch", disabled=esel_offen):
        state.hilfen.add("eselsbruecke")
        st.rerun()

    if esel_offen:
        st.markdown(speech_html("denkt", "Eselsbrücke", word.merkhilfe), unsafe_allow_html=True)
    if feedback is not None and not feedback.zaehlt:
        # Hinweis bei leerer Eingabe (GF-03)
        st.markdown(
            speech_html(feedback.stimmung, feedback.titel, feedback.text), unsafe_allow_html=True
        )
    elif not state.hilfen and task.stufe < MAX_STUFE:
        st.caption(
            "Tipp: Schaffst du es ohne Hilfe, bekommst du bei diesem Wort "
            "beim nächsten Mal weniger Lesehilfe."
        )


# ---------------------------------------------------------------------------
# 6. Seite: Auswertung (GF-06)
# ---------------------------------------------------------------------------


def page_summary() -> None:
    session = state.session
    richtig = sum(
        1 for _, e in session.ergebnisse if e in (Ergebnis.RICHTIG, Ergebnis.RICHTIG_MIT_HILFE)
    )
    ohne_hilfe = sum(1 for _, e in session.ergebnisse if e == Ergebnis.RICHTIG)
    gesamt = len(session.ergebnisse)

    # Wurde durch diese Sitzung eine neue Lektion freigeschaltet?
    alle = statuses()
    neu_frei = sum(1 for s in alle if s.freigeschaltet) > state.vorher_frei
    naechste = current_lesson(alle)

    if neu_frei and naechste is not None:
        st.balloons()
        st.markdown(
            speech_html(
                "froh",
                "やった！ Neue Lektion frei!",
                f"Du hast **{richtig} von {gesamt}** richtig. Jetzt wartet "
                f"**{naechste.lesson.titel}** auf dich.",
            ),
            unsafe_allow_html=True,
        )
    else:
        stimmung = "froh" if richtig / max(1, gesamt) >= 0.7 else "denkt"
        st.markdown(
            speech_html(
                stimmung,
                "おつかれさま！ Gut gemacht!",
                f"Du hast **{richtig} von {gesamt}** Aufgaben richtig gelöst"
                f" – davon **{ohne_hilfe}** ganz ohne Hilfe.",
            ),
            unsafe_allow_html=True,
        )

    m1, m2, m3 = st.columns(3)
    m1.metric("Richtig", f"{richtig}/{gesamt}")
    m2.metric("Ohne Hilfe", ohne_hilfe)
    m3.metric("Wiederholt", len(session.gezeigt) - len(set(session.gezeigt)))

    st.markdown("#### Deine Wörter in dieser Sitzung")
    symbole = {
        Ergebnis.RICHTIG: "✅ richtig",
        Ergebnis.RICHTIG_MIT_HILFE: "☑️ richtig mit Hilfe",
        Ergebnis.FALSCH: "❌ falsch",
        Ergebnis.UNBEKANNT: "❔ nicht gewusst",
    }
    tabelle = [
        {
            "Wort": WORDS_BY_ID[wid].wort,
            "Lesung": WORDS_BY_ID[wid].lesung,
            "Bedeutung": WORDS_BY_ID[wid].bedeutung,
            "Ergebnis": symbole.get(e, e.value),
            "Hilfestufe jetzt": stufen_punkte(state.saved.fortschritt[wid].stufe),
        }
        for wid, e in session.ergebnisse
    ]
    st.dataframe(tabelle, hide_index=True, width="stretch")

    c1, c2 = st.columns(2)
    if neu_frei and naechste is not None:
        if c1.button(f"{naechste.lesson.symbol} Nächste Lektion", type="primary", width="stretch"):
            start_session(naechste.lesson.id)
            st.rerun()
    elif c1.button("Nochmal üben 🔁", type="primary", width="stretch"):
        start_session(session.lektion_id)
        st.rerun()
    if c2.button("Zum Lernpfad", width="stretch"):
        state.seite = "pfad"
        st.rerun()


# ---------------------------------------------------------------------------
# 7. Seite: Karteikarten
# ---------------------------------------------------------------------------


def page_flashcards() -> None:
    st.markdown(
        speech_html(
            "hallo",
            "Karteikarten",
            "Schau dir die Karte an, überleg kurz und dreh sie um. "
            "Sei ehrlich zu dir: Nur du weißt, ob du es wirklich wusstest!",
        ),
        unsafe_allow_html=True,
    )

    alle = statuses()
    offen = [s.lesson for s in alle if s.freigeschaltet]
    optionen = {"alle": "Alle freigeschalteten Wörter"}
    optionen.update({lesson.id: f"{lesson.symbol} {lesson.titel}" for lesson in offen})

    c1, c2 = st.columns(2)
    stapel_id = c1.selectbox("Stapel", options=list(optionen), format_func=optionen.get)
    richtung = c2.radio(
        "Richtung",
        options=["jp", "de"],
        horizontal=True,
        format_func={"jp": "Japanisch → Deutsch", "de": "Deutsch → Japanisch"}.get,
    )

    stapel = (
        unlocked_word_ids(alle) if stapel_id == "alle" else list(LESSONS_BY_ID[stapel_id].woerter)
    )
    faecher = state.saved.karteikarten

    # Neue Karte ziehen, wenn noch keine da ist oder der Stapel gewechselt wurde.
    if state.karte not in stapel:
        state.karte = next_card(faecher, stapel, None, state.rng)
        state.umgedreht = False

    anzahl = box_counts(faecher, stapel)
    st.markdown(
        '<div class="faecher">'
        + "".join(f'<span class="fach">Fach {f}: <b>{n}</b></span>' for f, n in anzahl.items())
        + "</div>",
        unsafe_allow_html=True,
    )

    word: Word = WORDS_BY_ID[state.karte]
    st.markdown(flashcard_html(word, state.umgedreht, richtung), unsafe_allow_html=True)
    st.caption(f"Diese Karte liegt in Fach {box_of(faecher, word.id)}.")

    if not state.umgedreht:
        if st.button("Karte umdrehen 🔄", type="primary", width="stretch"):
            state.umgedreht = True
            st.rerun()
        return

    def bewerten(gewusst: bool) -> None:
        rate_card(faecher, word.id, gewusst)
        save()
        state.karte = next_card(faecher, stapel, word.id, state.rng)
        state.umgedreht = False

    b1, b2 = st.columns(2)
    if b1.button("😕 Nicht gewusst", width="stretch"):
        bewerten(False)
        st.rerun()
    if b2.button("😊 Gewusst", type="primary", width="stretch"):
        bewerten(True)
        st.rerun()


# ---------------------------------------------------------------------------
# 8. Die passende Seite anzeigen
# ---------------------------------------------------------------------------

if state.seite == "uebung" and state.task is not None:
    page_exercise()
elif state.seite == "ende" and state.session is not None:
    page_summary()
elif state.seite == "karten":
    page_flashcards()
else:
    page_path()

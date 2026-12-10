"""Wort-Lektion: abwechselnde Aufgaben (Lesen, Hören, Zeichenblöcke), Memory und Dialog.

Ablauf (die Regeln stehen in arigato/lektion.py):
    start_lektion()      -> Plan erstellen, erster Schritt
    schritt_vorbereiten() -> Aufgabe / Memory / Dialog für den aktuellen Schritt anlegen
    naechster_schritt()   -> einen Schritt weiter (am Ende: Auswertung)
"""

from __future__ import annotations

import streamlit as st

from arigato.learning import (
    ART_BLOECKE,
    ART_HOEREN,
    MAX_STUFE,
    STUFEN_NAMEN,
    Ergebnis,
    Session,
    aids_for_level,
    apply_answer,
    build_feedback,
    choose_next_task,
    classify_answer,
    classify_blocks,
    classify_input,
)
from arigato.lektion import (
    SCHRITT_DIALOG,
    SCHRITT_MEMORY,
    WORT_SCHRITTE,
    anzahl_wort_aufgaben,
    build_plan,
    check_dialog,
    dialog_optionen,
    memory_paare,
)
from arigato.memory import PAAR, new_game
from arigato.path import current_station, unlocked_word_ids
from arigato.render import (
    KREISZAHLEN,
    characters_html,
    dialog_audio_text,
    dialog_html,
    sentence_html,
    speech_html,
    table_html,
)
from arigato.storage import log_attempt
from seiten.gemeinsam import (
    aligato_wachstum,
    audio,
    bloecke_baukasten,
    daten,
    gehe_zu,
    gelernt,
    html,
    memory_spielfeld,
    save,
    settings,
    sprich,
    station_fertig_auswahl,
    statuses,
    stufen_punkte,
    zerlegung_von,
)

SCHRITT_NAMEN = {
    "lesen": "📖 Lesen",
    ART_HOEREN: "🔊 Hören",
    ART_BLOECKE: "🧱 Zeichenblöcke",
    SCHRITT_MEMORY: "🧩 Memory",
    SCHRITT_DIALOG: "💬 Dialog",
}


# ---------------------------------------------------------------------------
# Ablauf
# ---------------------------------------------------------------------------


def start_lektion(station_id: str | None) -> bool:
    """Startet eine Lektion (oder die gemischte Wiederholung, wenn station_id None ist).

    Returns:
        True, wenn die Lektion gestartet wurde. False, wenn es (noch) keine Wörter
        gibt – dann bleibt ALLES unverändert, und die App ist weiter normal nutzbar.
        (Früher wurde zuerst auf die Übungsseite gewechselt und erst danach
        festgestellt, dass es keine Wörter gibt. Dann hing die App in einer
        „halben“ Übung fest.)
    """
    d, s = daten(), st.session_state
    if station_id is None:
        pool = unlocked_word_ids(statuses())
        plan = build_plan(settings.sitzungslaenge, 0, mit_dialog=False)
    else:
        station = d.stations_by_id[station_id]
        pool = list(station.woerter)
        # Höchstens 2 Wort-Aufgaben pro Wort, sonst wird es langweilig.
        laenge = min(settings.sitzungslaenge, 2 * len(pool))
        plan = build_plan(laenge, len(pool), mit_dialog=station.dialog is not None)
    if not pool:
        return False  # erst prüfen, DANN den Zustand ändern

    s.pool = pool
    s.plan = plan
    s.schritt = 0
    s.station_id = station_id
    s.vorher_frei = sum(1 for st_ in statuses() if st_.freigeschaltet)
    s.session = Session(laenge=anzahl_wort_aufgaben(plan), lektion_id=station_id)
    s.sitzung_nr += 1
    s.dialog_ergebnis = None
    s.memory_zuege = None
    s.seite = "uebung"
    schritt_vorbereiten()
    return True


def vergleichs_woerter() -> list:
    """Wörter für falsche Antwortoptionen: alle Wörter desselben Kapitels."""
    d, s = daten(), st.session_state
    if s.station_id is None:
        return list(d.course.words)
    return d.kapitel_woerter[d.stations_by_id[s.station_id].kapitel_id]


def schritt_vorbereiten() -> None:
    """Legt alles für den aktuellen Schritt an."""
    d, s = daten(), st.session_state
    s.feedback = None
    s.hilfen = set()
    s.task = None
    if s.schritt >= len(s.plan):
        s.seite = "ende"
        return
    schritt = s.plan[s.schritt]
    pool_woerter = [d.words_by_id[wid] for wid in s.pool]
    if schritt in WORT_SCHRITTE:
        s.task = choose_next_task(
            s.session,
            pool_woerter,
            s.saved.fortschritt,
            s.rng,
            alle_woerter=vergleichs_woerter(),
            art=schritt,
        )
    elif schritt == SCHRITT_MEMORY:
        s.lektion_memory = new_game(memory_paare(pool_woerter, s.rng), s.rng)
    elif schritt == SCHRITT_DIALOG:
        dialog = d.stations_by_id[s.station_id].dialog
        s.dialog_optionen = dialog_optionen(dialog, pool_woerter, s.rng)
        s.dialog_ergebnis = None


def naechster_schritt() -> None:
    st.session_state.schritt += 1
    schritt_vorbereiten()


def handle_answer(
    auswahl: int | None,
    weiss_nicht: bool = False,
    eingabe: str | None = None,
) -> None:
    """Wertet eine Wort-Aufgabe aus, aktualisiert den Fortschritt und speichert.

    Args:
        auswahl:     gewählte Option (Lesen/Hören) oder None
        weiss_nicht: wurde „Weiß ich nicht“ gedrückt?
        eingabe:     getippter Text (Stufe 4) oder gebautes Wort (Zeichenblöcke)
    """
    s = st.session_state
    task = s.task
    word = daten().words_by_id[task.word_id]
    # Jede genutzte Hilfe (Lesehilfe ODER Eselsbrücke) zählt als Hilfe.
    hilfe = bool(s.hilfen)
    if task.ist_eingabe:
        ergebnis = classify_input(word, eingabe, hilfe, weiss_nicht)
    elif task.art == ART_BLOECKE:
        ergebnis = classify_blocks(word, eingabe, hilfe, weiss_nicht)
    else:
        ergebnis = classify_answer(task, auswahl, hilfe, weiss_nicht)
    getippt = eingabe if not weiss_nicht and (task.ist_eingabe or task.art == ART_BLOECKE) else None
    s.feedback = build_feedback(task, word, ergebnis, auswahl, eingabe=getippt)

    if not s.feedback.zaehlt:
        return  # leere/ungültige Eingabe: nichts speichern, nochmal versuchen

    apply_answer(s.session, s.saved.fortschritt, task, s.feedback)
    log_attempt(s.saved, task.word_id, ergebnis.value, s.feedback.stufe_neu)
    gelernt()
    save()


# ---------------------------------------------------------------------------
# Seite: Übung
# ---------------------------------------------------------------------------


def page_exercise() -> None:
    s = st.session_state
    if s.schritt >= len(s.plan):  # Sicherheitsnetz: Plan ist schon zu Ende
        s.seite = "ende"
        st.rerun()
    schritt = s.plan[s.schritt]
    if schritt in WORT_SCHRITTE and s.task is None:
        # Sicherheitsnetz: Ohne Aufgabe kann nichts angezeigt werden (z. B. alter,
        # unvollständiger Zustand). Dann zurück zum Lernpfad statt abzustürzen.
        gehe_zu("pfad")
    beschriftung = SCHRITT_NAMEN.get(schritt, schritt)
    st.progress(
        (s.schritt + 1) / len(s.plan),
        text=f"Schritt {s.schritt + 1} von {len(s.plan)} · {beschriftung}",
    )
    if schritt == SCHRITT_MEMORY:
        lektion_memory()
    elif schritt == SCHRITT_DIALOG:
        lektion_dialog()
    else:
        wort_aufgabe()


def wort_aufgabe() -> None:
    """Eine Wort-Aufgabe: Lesen (Auswahl oder Eingabe), Hören oder Zeichenblöcke."""
    d, s = daten(), st.session_state
    task, feedback = s.task, s.feedback
    word = d.words_by_id[task.word_id]
    beantwortet = feedback is not None and feedback.zaehlt

    aids = aids_for_level(task.stufe)
    lesehilfe = "lesehilfe" in s.hilfen
    # Nach der Antwort zeigen wir immer alle Hilfen (Lernmoment!).
    zeige_furigana = aids.furigana or lesehilfe or beantwortet
    zeige_romaji = aids.romaji or lesehilfe or beantwortet

    titel = d.stations_by_id[s.station_id].titel if s.station_id else "Gemischt"
    badges = '<span class="badge neu">✨ NEUES WORT</span>' if task.ist_neu else ""
    badges += f'<span class="badge">{titel}</span><span class="badge">{word.schrift}</span>'
    if task.art not in (ART_HOEREN, ART_BLOECKE):
        badges += f'<span class="badge">Hilfe: {STUFEN_NAMEN[task.stufe]}</span>'
    if task.ist_wiederholung:
        badges += '<span class="badge rot">Wiederholung</span>'

    # Was oben auf der Aufgabenkarte steht
    if beantwortet or task.art not in (ART_HOEREN, ART_BLOECKE):
        mitte = sentence_html(word, zeige_furigana, zeige_romaji)
    elif task.art == ART_HOEREN:
        mitte = '<div class="satz">🔊 ？</div>'
    else:
        mitte = f'<div class="karte-de">{word.bedeutung}</div>'

    frage = {
        ART_HOEREN: "Hör genau hin: Welches Wort wird vorgelesen?",
        ART_BLOECKE: f"Baue das japanische Wort für „{word.bedeutung}“ aus den Zeichenblöcken.",
    }.get(task.art, "Was bedeutet das markierte Wort?")
    if task.ist_eingabe:
        frage = "Was bedeutet das markierte Wort? Tippe die Bedeutung auf Deutsch ein."

    extra = ""
    if beantwortet:
        extra = f'<div class="deutsch">„{word.satz_deutsch}“</div>'
        extra += characters_html(zerlegung_von(word))
    klasse = "aufgabe neu" if task.ist_neu else "aufgabe"
    html(
        f'<div class="{klasse}"><div class="badges">{badges}</div>{mitte}{extra}'
        f'<div class="frage">{frage}</div></div>'
    )

    # Hören: Das Wort vorlesen (vor der Antwort nur das Wort, danach der ganze Satz)
    if task.art == ART_HOEREN and not beantwortet:
        audio(word.lesung, "Wort anhören")
    if beantwortet:
        audio(word.satz_lesung, "Satz anhören")
        html(speech_html(feedback.stimmung, feedback.titel, feedback.text, aligato_wachstum()))
        letzter = s.schritt + 1 >= len(s.plan)
        if st.button(
            "Zur Auswertung →" if letzter else "Weiter →", type="primary", width="stretch"
        ):
            naechster_schritt()
            st.rerun()
        return

    if task.ist_neu:
        sprich(
            "hallo",
            "Ein neues Wort!",
            "Dieses Wort siehst du zum ersten Mal. Schau es dir in Ruhe an – falsch raten "
            "ist erlaubt: Danach weißt du es!",
        )

    widget_id = f"{s.sitzung_nr}_{s.schritt}"
    if task.ist_eingabe:
        # FINALE STUFE: eigene Eingabe. Ein Formular schickt die Antwort erst ab,
        # wenn man „Prüfen“ klickt oder Enter drückt.
        with st.form(key=f"eingabe_form_{widget_id}", border=False):
            eingabe = st.text_input(
                "Deine Antwort (auf Deutsch)",
                key=f"eingabe_{widget_id}",
                placeholder="Bedeutung eintippen …",
                autocomplete="off",
            )
            c1, c2 = st.columns(2)
            pruefen = c1.form_submit_button("Prüfen ✓", type="primary", width="stretch")
            weiss = c2.form_submit_button("Weiß ich nicht", width="stretch")
        if pruefen or weiss:
            handle_answer(None, weiss_nicht=weiss, eingabe=eingabe)
            st.rerun()
    elif task.art == ART_BLOECKE:
        gebaut, pruefen, weiss = bloecke_baukasten(f"lek_{widget_id}", task.optionen)
        if pruefen or weiss:
            handle_answer(None, weiss_nicht=weiss, eingabe=gebaut)
            st.rerun()
    else:
        auswahl = st.radio(
            "Antwort",
            options=range(len(task.optionen)),
            format_func=lambda i: task.optionen[i],
            index=None,
            key=f"antwort_{widget_id}",
            label_visibility="collapsed",
            horizontal=task.art == ART_HOEREN,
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
    if (
        task.art not in (ART_HOEREN, ART_BLOECKE)
        and aids.on_demand
        and h1.button("👀 Lesehilfe zeigen", width="stretch", disabled=lesehilfe)
    ):
        s.hilfen.add("lesehilfe")
        st.rerun()
    esel_offen = "eselsbruecke" in s.hilfen
    if word.merkhilfe and h2.button("💡 Eselsbrücke", width="stretch", disabled=esel_offen):
        s.hilfen.add("eselsbruecke")
        st.rerun()

    if esel_offen:
        sprich("denkt", "Eselsbrücke", word.merkhilfe)
    if feedback is not None and not feedback.zaehlt:
        sprich(feedback.stimmung, feedback.titel, feedback.text)  # Hinweis (GF-03)
    elif not s.hilfen and task.stufe < MAX_STUFE and task.art not in (ART_HOEREN, ART_BLOECKE):
        st.caption(
            "Tipp: Schaffst du es ohne Hilfe, bekommst du bei diesem Wort beim nächsten Mal "
            "weniger Lesehilfe."
        )


def lektion_memory() -> None:
    """Memory-Runde mitten in der Lektion (verändert keine Hilfestufen)."""
    s = st.session_state
    game = s.lektion_memory
    sprich("hallo", "Memory-Pause!", "Finde die Paare: japanisches Wort ↔ Bedeutung.")
    ergebnis = memory_spielfeld(game, f"lek{s.sitzung_nr}")
    if ergebnis is not None:
        if ergebnis == PAAR:
            gelernt()
            save()
        st.rerun()
    if game.fertig:
        s.memory_zuege = game.zuege
        sprich("froh", "すごい！ Alle Paare gefunden!", f"Du hast **{game.zuege} Züge** gebraucht.")
        if st.button("Weiter →", type="primary", width="stretch"):
            naechster_schritt()
            st.rerun()
    elif st.button("Memory überspringen", width="stretch"):
        naechster_schritt()
        st.rerun()


def lektion_dialog() -> None:
    """Der Dialog am Ende der Lektion: Wörter in die Lücken einsetzen."""
    d, s = daten(), st.session_state
    dialog = d.stations_by_id[s.station_id].dialog
    wbi = d.words_by_id

    if s.dialog_ergebnis is None:
        sprich(
            "hallo",
            "Zum Schluss: ein Dialog aus dem Alltag",
            "Lies das Gespräch und setze die passenden Wörter aus der Lektion in die Lücken ein.",
        )
        html(dialog_html(dialog, wbi))
        luecken = dialog.luecken
        antworten = []
        spalten = st.columns(min(3, len(luecken)))
        for i, _ in enumerate(luecken):
            antworten.append(
                spalten[i % len(spalten)].selectbox(
                    f"Lücke {KREISZAHLEN[i] if i < len(KREISZAHLEN) else i + 1}",
                    options=s.dialog_optionen,
                    index=None,
                    format_func=lambda wid: wbi[wid].wort,
                    key=f"dlg_{s.sitzung_nr}_{i}",
                    placeholder="Wort wählen …",
                )
            )
        if st.button("Dialog prüfen ✓", type="primary", width="stretch"):
            if any(a is None for a in antworten):
                st.warning("Bitte fülle zuerst alle Lücken aus.")
            else:
                ergebnis = check_dialog(dialog, antworten)
                for wid, ok in zip(luecken, ergebnis.richtig, strict=True):
                    log_attempt(s.saved, wid, "richtig" if ok else "falsch", 0, art="dialog")
                s.dialog_ergebnis = ergebnis
                gelernt()
                save()
                st.rerun()
        return

    ergebnis = s.dialog_ergebnis
    html(dialog_html(dialog, wbi, ergebnis))
    audio(dialog_audio_text(dialog, wbi), "Dialog anhören")
    if ergebnis.anzahl_richtig == ergebnis.anzahl:
        sprich("froh", "Perfekt! すごい！", "Du hast alle Lücken richtig gefüllt.")
    else:
        sprich(
            "denkt",
            f"{ergebnis.anzahl_richtig} von {ergebnis.anzahl} richtig",
            "Schau dir die rot markierten Lücken noch einmal an – "
            "dort steht jetzt das richtige Wort.",
        )
    if st.button("Zur Auswertung →", type="primary", width="stretch"):
        naechster_schritt()
        st.rerun()


# ---------------------------------------------------------------------------
# Seite: Auswertung (GF-06)
# ---------------------------------------------------------------------------


def page_summary() -> None:
    d, s = daten(), st.session_state
    session = s.session
    richtig = sum(
        1 for _, e in session.ergebnisse if e in (Ergebnis.RICHTIG, Ergebnis.RICHTIG_MIT_HILFE)
    )
    ohne_hilfe = sum(1 for _, e in session.ergebnisse if e == Ergebnis.RICHTIG)
    gesamt = len(session.ergebnisse)

    alle = statuses()
    neu_frei = sum(1 for x in alle if x.freigeschaltet) > s.vorher_frei
    naechste = current_station(alle)
    # Hat diese Lektion ihre Anforderungen erfüllt (alle Wörter mindestens Stufe 2)?
    erfuellt = s.station_id is not None and any(
        x.station.id == s.station_id and x.abgeschlossen for x in alle
    )

    if neu_frei and naechste is not None:
        st.balloons()
        sprich(
            "froh",
            "やった！ Neue Station frei!",
            f"Du hast **{richtig} von {gesamt}** Aufgaben richtig. Jetzt wartet "
            f"**{naechste.station.titel}** auf dich.",
        )
    else:
        stimmung = "froh" if richtig / max(1, gesamt) >= 0.7 else "denkt"
        sprich(
            stimmung,
            "おつかれさま！ Gut gemacht!",
            f"Du hast **{richtig} von {gesamt}** Aufgaben richtig gelöst"
            f" – davon **{ohne_hilfe}** ganz ohne Hilfe.",
        )

    wie_weiter(erfuellt)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Richtig", f"{richtig}/{gesamt}")
    m2.metric("Ohne Hilfe", ohne_hilfe)
    m3.metric("Neue Wörter", len(session.neue_woerter))
    if s.dialog_ergebnis is not None:
        m4.metric("Dialog", f"{s.dialog_ergebnis.anzahl_richtig}/{s.dialog_ergebnis.anzahl}")
    else:
        m4.metric("Wiederholt", len(session.gezeigt) - len(set(session.gezeigt)))

    st.markdown("#### Deine Wörter in dieser Lektion")
    symbole = {
        Ergebnis.RICHTIG: "✅ richtig",
        Ergebnis.RICHTIG_MIT_HILFE: "☑️ richtig mit Hilfe",
        Ergebnis.FALSCH: "❌ falsch",
        Ergebnis.UNBEKANNT: "❔ nicht gewusst",
    }
    tabelle = []
    schon_markiert: set[str] = set()
    for wid, e in session.ergebnisse:
        # „✨ neu“ nur beim ersten Auftreten eines neu gelernten Wortes
        ist_neu = wid in session.neue_woerter and wid not in schon_markiert
        schon_markiert.add(wid)
        w = d.words_by_id[wid]
        tabelle.append(
            {
                "Wort": w.wort,
                "Neu": "✨ neu" if ist_neu else "",
                "Lesung": w.lesung,
                "Bedeutung": w.bedeutung,
                "Ergebnis": symbole.get(e, e.value),
                "Hilfestufe jetzt": stufen_punkte(s.saved.fortschritt[wid].stufe),
            }
        )
    html(table_html(tabelle))


def wie_weiter(erfuellt: bool) -> None:
    """Knöpfe am Ende der Auswertung: wiederholen, zurück zum Lernpfad (oder weiter)."""
    s = st.session_state
    if erfuellt:
        # Anforderungen erfüllt -> fragen, wie es weitergehen soll.
        station_fertig_auswahl(
            "Anforderungen erfüllt!",
            "Alle Wörter dieser Lektion sitzen. Möchtest du die Lektion wiederholen oder "
            "zurück zum Lernpfad?",
            "🔁 Lektion wiederholen",
            lambda: start_lektion(s.station_id),
        )
        return
    c1, c2 = st.columns(2)
    if c1.button("Nochmal üben 🔁", type="primary", width="stretch"):
        start_lektion(s.station_id)
        st.rerun()
    if c2.button("Zum Lernpfad", width="stretch"):
        gehe_zu("pfad")

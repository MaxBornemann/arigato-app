"""Schriftzeichen lernen (Hiragana, Katakana, Kanji) und Tests im Lernpfad.

Zwei Arten, diese Seite zu öffnen:
    - aus dem LERNPFAD (eine Zeichen-Station): geübt werden die Reihen dieser
      Station plus alle Reihen davor (alte Reihen werden weiter abgefragt).
    - über das MENÜ („あ Zeichen lernen“): freies Üben. Standard ist
      „automatisch“ – Reihen kommen nacheinander dazu, sobald die bisherigen sitzen.
"""

from __future__ import annotations

import streamlit as st

from arigato.flashcards import ANZAHL_FAECHER
from arigato.path import reihen_bis
from arigato.render import kana_card_html, kana_row_html
from arigato.storage import log_attempt
from arigato.zeichen import (
    ART_EINGABE,
    ART_HOER_WAHL,
    ART_ZEICHEN_WAHL,
    TEST_BESTEHEN,
    ZeichenReihe,
    aussprache_text,
    auto_reihen,
    beispielwort,
    check_zeichen_answer,
    choose_zeichen,
    introduce_zeichen,
    is_new,
    ist_bestanden,
    make_erste_uebung,
    make_test,
    make_zeichen_task,
    rate_zeichen,
    status_counts,
)
from seiten.gemeinsam import (
    audio,
    daten,
    gehe_zu,
    gelernt,
    html,
    save,
    sprich,
    station_fertig_auswahl,
    statuses,
)

SATZ_LABEL = {"hiragana": "あ Hiragana", "katakana": "ア Katakana", "kanji": "漢 Kanji"}


# ---------------------------------------------------------------------------
# Start aus dem Lernpfad
# ---------------------------------------------------------------------------


def start_zeichen_station(station_id: str) -> None:
    s = st.session_state
    s.zeichen_station = station_id
    s.zeichen_task = None
    s.seite = "zeichen"


def start_test(station_id: str) -> None:
    """Startet einen Test über alle Reihen, die bis zu dieser Station dran waren."""
    d, s = daten(), st.session_state
    station = d.stations_by_id[station_id]
    satz = d.saetze[station.satz]
    pool = satz.zeichen_der_reihen(reihen_bis(d.course.stationen, station))
    s.test_station = station_id
    s.test_aufgaben = make_test(pool, satz.alle, s.rng)
    s.test_index = 0
    s.test_richtig = 0
    s.test_antwort = None
    s.test_nr += 1
    s.seite = "test"


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------


def _frage_und_karte(task, z) -> None:
    """Zeigt die große Karte und die Frage passend zur Aufgabenart."""
    if task.art == ART_HOER_WAHL:
        _hoer_frage(z)
    elif task.art == ART_ZEICHEN_WAHL:
        html(kana_card_html(z.antwort, japanisch=False))
        st.markdown(
            "**Welches Kanji bedeutet das?**"
            if z.ist_kanji
            else "**Welches Zeichen liest man so?**"
        )
    else:
        html(kana_card_html(z.zeichen))
        st.markdown(
            "**Was bedeutet dieses Kanji?**" if z.ist_kanji else "**Wie liest man dieses Zeichen?**"
        )


def _hoer_frage(z) -> None:
    """Höraufgabe: Das Zeichen wird vorgelesen, die Lösung ist verdeckt.

    Nicht jedes Gerät hat eine japanische Stimme. Deshalb gibt es den Knopf
    „Kein Ton?“: Dann steht die Umschrift auf der Karte, und die Aufgabe wird
    zu „Welches Zeichen liest man so?“. So kommt niemand nicht weiter.
    """
    s = st.session_state
    if s.zeichen_ohne_ton:
        html(kana_card_html(z.antwort, japanisch=False))
        st.markdown("**Welches Zeichen liest man so?**")
        return
    html(kana_card_html("🔊 ？", japanisch=False))
    st.markdown("**Hör genau hin: Welches Zeichen hörst du?**")
    audio(aussprache(z)[0], "Anhören", tempo=0.7)
    if st.button("🔇 Kein Ton? Umschrift zeigen", key=f"ohne_ton_{s.zeichen_nr}"):
        s.zeichen_ohne_ton = True
        st.rerun()


def _loesung_text(z) -> str:
    if z.ist_kanji:
        lesungen = f" (Lesungen: {z.lesungen})" if z.lesungen else ""
        return f"**{z.zeichen}** bedeutet **{z.antwort}**{lesungen}."
    return f"**{z.zeichen}** liest man **{z.antwort}**."


def aussprache(z) -> tuple[str | None, str]:
    """Was beim 🔊-Knopf vorgelesen wird – und eine Erklärung dazu.

    Kana:  Zeichen + Beispielwort + Zeichen, z. B. „あ。あさ の あ。“
           (ein einzelnes Zeichen allein klingt oft abgehackt).
    Kanji: die erste Kun-Lesung (die japanische Lesung).

    Returns:
        (Text zum Vorlesen oder None, Erklärung für die Anzeige – oder "")
    """
    if not z.ist_kanji:
        beispiel = beispielwort(z, daten().course.words)
        if beispiel is None:
            return aussprache_text(z), f"Du hörst: {z.zeichen} – zweimal."
        return (
            aussprache_text(z, beispiel),
            f"Du hörst: {z.zeichen} · {beispiel.lesung} ({beispiel.romaji} = "
            f"{beispiel.bedeutung}) · {z.zeichen}",
        )
    if "/" in z.lesungen:
        kun = z.lesungen.split("/")[1].split(",")[0]
        return kun.replace("(", "").replace(")", "").strip() or None, ""
    return z.lesungen.split(",")[0].strip() or None, ""


def zeichen_audio(z) -> None:
    """🔊-Knopf für ein Zeichen (langsam) mit kleiner Erklärung darunter."""
    vorlesen, erklaerung = aussprache(z)
    if vorlesen is None:
        return
    audio(vorlesen, "Aussprache anhören", tempo=0.7)
    if erklaerung:
        st.caption(erklaerung)


def lernschritte(aktiv: int) -> None:
    """Zeigt, wo man beim Lernen eines NEUEN Zeichens gerade steht.

    ① Kennenlernen -> ② Ausprobieren -> ③ Weiter üben (gemischt mit den anderen)
    """
    namen = ["① Kennenlernen", "② Ausprobieren", "③ Weiter üben"]
    teile = [f"**{n}**" if i == aktiv else n for i, n in enumerate(namen)]
    st.caption(" → ".join(teile))


def stufen_erklaerung() -> None:
    """Erklärt die Lernstände neu / im Lernen / gelernt / sicher (aufklappbar)."""
    with st.expander("ℹ️ Was bedeuten „neu“, „im Lernen“, „gelernt“ und „sicher“?"):
        st.markdown(
            "Jedes Zeichen liegt in einem von drei **Fächern** – wie bei einer Lernkartei:\n\n"
            "| Stand | Fach | Was heißt das? |\n"
            "|---|---|---|\n"
            "| **neu** | – | noch nicht vorgestellt |\n"
            "| **im Lernen** | 1 | gerade kennengelernt oder zuletzt falsch beantwortet |\n"
            "| **im Lernen**, aber schon **gelernt** | 2 | einmal ohne Hilfe richtig – "
            "zählt für die Station |\n"
            "| **sicher** | 3 | zweimal ohne Hilfe richtig, ohne Fehler dazwischen |\n\n"
            "Richtig ohne Hilfe → ein Fach weiter. Falsch → zurück in Fach 1.\n\n"
            "**Eine Station ist geschafft**, wenn alle ihre neuen Zeichen *gelernt* sind "
            "(mindestens Fach 2). Sie müssen also noch nicht *sicher* sein – die Zeichen "
            "kommen in den nächsten Stationen und Tests immer wieder dran.\n\n"
            "**Was solltest du wiederholen?** Alles, was noch *im Lernen* ist. Die App "
            "wählt diese Zeichen beim Üben automatisch häufiger aus."
        )


def zeichen_tabelle(satz_id: str) -> None:
    """Die ganze Zeichentabelle mit Farben für den Lernstand und den Merkhilfen."""
    d, faecher = daten(), st.session_state.saved.zeichen
    satz = d.saetze[satz_id]
    zaehler = status_counts(satz.alle, faecher)
    html(
        f'<div class="kana-legende"><span class="kana-neu"></span>neu ({zaehler["neu"]})'
        f'<span class="kana-lernen"></span>im Lernen ({zaehler["lernen"]})'
        f'<span class="kana-sicher"></span>sicher ({zaehler["sicher"]})</div>'
    )
    stufen_erklaerung()

    def status(zeichen: str) -> str:
        if is_new(faecher, zeichen):
            return "neu"
        return "sicher" if faecher[zeichen] >= ANZAHL_FAECHER else "lernen"

    def zeige(reihe: ZeichenReihe) -> None:
        st.markdown(f"**{reihe.titel}**")
        html(
            kana_row_html(
                [(z.zeichen, z.antwort, status(z.zeichen)) for z in reihe.zeichen],
                kanji=satz.art == "kanji",
            )
        )
        with st.expander("Merkhilfen" + (" und Lesungen" if satz.art == "kanji" else "")):
            if reihe.hinweis:
                st.caption(f"💡 {reihe.hinweis}")
            zeilen = []
            for z in reihe.zeichen:
                lesung = f" · {z.lesungen}" if z.lesungen else ""
                zeilen.append(f"- **{z.zeichen}** ({z.antwort}{lesung}): {z.merkhilfe}")
            st.markdown("\n".join(zeilen))

    grund = [r for r in satz.reihen if not r.zusatz]
    zusatz = [r for r in satz.reihen if r.zusatz]
    for reihe in grund:
        zeige(reihe)
    if zusatz:
        st.markdown("#### Mit ゛ (Tenten) und ゜ (Maru)")
        st.caption("Zwei kleine Striche oder ein Kreis verändern den Anfangslaut: か ka → が ga.")
        for reihe in zusatz:
            zeige(reihe)


# ---------------------------------------------------------------------------
# Seite: Zeichen lernen
# ---------------------------------------------------------------------------


def page_zeichen() -> None:
    d, s = daten(), st.session_state
    station = d.stations_by_id.get(s.zeichen_station) if s.zeichen_station else None

    if station is not None:
        satz_id = station.satz
        satz = d.saetze[satz_id]
        reihen = reihen_bis(d.course.stationen, station)
        neue_titel = ", ".join(r.titel for r in satz.reihen if r.id in station.reihen)
        sprich(
            "hallo",
            f"Station: {station.titel}",
            f"Neu: **{neue_titel}**. Die Reihen davor übst du gleich mit – so bleiben sie frisch.",
        )
        ansicht = "ueben"
    else:
        sprich(
            "hallo",
            "Zeichen lernen",
            "Wähle eine Schrift. Neue Zeichen stelle ich dir zuerst vor, danach üben wir sie. "
            "Im Modus „automatisch“ kommen die Reihen nacheinander dazu.",
        )
        c1, c2 = st.columns([2, 1])
        satz_id = c1.segmented_control(
            "Schrift",
            options=list(SATZ_LABEL),
            format_func=SATZ_LABEL.get,
            default="hiragana",
            required=True,
            key="zeichen_satz_wahl",
        )
        ansicht = c2.segmented_control(
            "Ansicht",
            options=["ueben", "tabelle"],
            format_func={"ueben": "✏️ Üben", "tabelle": "📋 Alle Zeichen"}.get,
            default="ueben",
            required=True,
            key="zeichen_ansicht",
        )
        satz = d.saetze[satz_id]
        if ansicht == "tabelle":
            zeichen_tabelle(satz_id)
            return
        reihen = reihen_waehlen(satz)
        if not reihen:
            st.info("Wähle mindestens eine Reihe aus.")
            return

    pool = satz.zeichen_der_reihen(reihen)
    faecher = s.saved.zeichen
    zaehler = status_counts(pool, faecher)
    st.progress(
        zaehler["sicher"] / len(pool),
        text=f"{zaehler['sicher']} von {len(pool)} Zeichen sicher · "
        f"{zaehler['lernen']} im Lernen · {zaehler['neu']} neu",
    )
    if station is not None:
        # Für die Station zählt „gelernt“ (Fach 2), nicht „sicher“ (Fach 3).
        status = next(x for x in statuses() if x.station.id == station.id)
        st.caption(
            f"Für diese Station: **{status.erledigt} von {status.gesamt}** neuen Zeichen "
            "gelernt (mindestens Fach 2)."
        )
    stufen_erklaerung()
    zeichen_ueben(pool, satz.alle, station)


def reihen_waehlen(satz) -> list[str]:
    """Freies Üben: Reihen automatisch ergänzen oder selbst auswählen."""
    s = st.session_state
    gespeichert = s.saved.zeichen_reihen.get(satz.id)
    auto = st.toggle(
        "Reihen automatisch ergänzen",
        value=gespeichert is None,
        key=f"auto_{satz.id}",
        help="Sobald alle Zeichen der bisherigen Reihen gelernt sind, kommt die nächste dazu.",
    )
    if auto:
        if gespeichert is not None:  # Wechsel zu „automatisch“ merken
            del s.saved.zeichen_reihen[satz.id]
            save()
        reihen = auto_reihen(satz, s.saved.zeichen)
        titel = [r.titel for r in satz.reihen if r.id in reihen]
        st.caption(f"Geübt wird gerade: {', '.join(titel)}")
        return reihen
    gewaehlt = st.multiselect(
        "Welche Reihen möchtest du üben?",
        options=[r.id for r in satz.reihen],
        default=gespeichert or auto_reihen(satz, s.saved.zeichen),
        format_func=lambda rid: next(r.titel for r in satz.reihen if r.id == rid),
        key=f"reihen_{satz.id}",
    )
    sortiert = [r.id for r in satz.reihen if r.id in gewaehlt]
    if sortiert and sortiert != gespeichert:
        s.saved.zeichen_reihen[satz.id] = sortiert
        save()
    return sortiert


def naechste_zeichen_aufgabe(pool: list, alle: list, letzte: str | None) -> None:
    s = st.session_state
    z = choose_zeichen(pool, s.saved.zeichen, letzte, s.rng)
    s.zeichen_task = make_zeichen_task(z, s.saved.zeichen, alle, s.rng)
    s.zeichen_antwort = None
    s.zeichen_hilfe = False
    s.zeichen_hinweis = None
    s.zeichen_ohne_ton = False
    s.zeichen_nr += 1


def station_geschafft(station) -> bool:
    """Ist die Zeichen-Station (jetzt) geschafft?"""
    return next(x for x in statuses() if x.station.id == station.id).abgeschlossen


def zeichen_beantworten(richtig: bool | None, gewaehlt: str, weiss_nicht: bool, station) -> None:
    """Wertet eine Antwort aus, verschiebt das Zeichen und speichert."""
    s = st.session_state
    if weiss_nicht:
        richtig = False
    if richtig is None:
        s.zeichen_hinweis = (
            "Tippe bitte zuerst eine Antwort ein – oder drücke „Weiß ich nicht“."
            if s.zeichen_task.art == ART_EINGABE
            else "Wähle bitte zuerst eine Antwort aus – oder drücke „Weiß ich nicht“."
        )
        return
    vorher = station is not None and station_geschafft(station)
    zeichen = s.zeichen_task.zeichen
    # Die Aufgabe direkt nach der Vorstellung („Ausprobieren“) zählt wie eine
    # Antwort mit Hilfe: Richtig -> Fach bleibt, falsch -> Fach 1.
    hilfe = s.zeichen_hilfe or s.zeichen_task.direkt
    fach = rate_zeichen(s.saved.zeichen, zeichen, richtig, hilfe=hilfe)
    log_attempt(s.saved, zeichen, "richtig" if richtig else "falsch", fach, art="zeichen")
    gelernt()
    save()
    s.zeichen_antwort = {
        "richtig": richtig,
        "gewaehlt": gewaehlt,
        "weiss": weiss_nicht,
        "fach": fach,
    }
    s.zeichen_hinweis = None
    if station is not None and not vorher and station_geschafft(station):
        # Nach dem nächsten „Weiter“ fragen wir, wie es weitergehen soll.
        s.station_fertig = station.id


def zeichen_ueben(pool: list, alle: list, station) -> None:
    """Die Übung: vorstellen, auswählen, eintippen."""
    d, s = daten(), st.session_state
    if s.zeichen_task is None or s.zeichen_task.zeichen not in {z.zeichen for z in pool}:
        naechste_zeichen_aufgabe(pool, alle, None)
    task = s.zeichen_task
    z = d.zeichen_by_char[task.zeichen]
    satz = d.saetze[z.satz_id]
    reihe = next(r for r in satz.reihen if r.id == z.reihe_id)
    nr = s.zeichen_nr

    # Station gerade geschafft? Dann fragen: weiter üben, zurück oder nächste Station?
    if station is not None and s.station_fertig == station.id and s.zeichen_antwort is None:

        def weiter_ueben() -> None:
            s.station_fertig = None

        station_fertig_auswahl(
            f"Station „{station.titel}“ geschafft!",
            "Alle neuen Zeichen dieser Station sind **gelernt** (jedes mindestens einmal "
            "ohne Hilfe richtig erkannt). Die nächste Station ist jetzt frei. Zeichen, die "
            "noch „im Lernen“ sind, kommen beim Weiterüben und in den nächsten Stationen "
            "wieder dran, bis sie „sicher“ sind.",
            "🔁 Weiter üben",
            weiter_ueben,
        )
        return

    # --- a) Neues Zeichen vorstellen -------------------------------------
    if task.ist_vorstellung:
        unter = f"bedeutet: **{z.antwort}**" if z.ist_kanji else f"gesprochen: **{z.antwort}**"
        lernschritte(0)  # zeigt: ① Kennenlernen (aktiv) → ② Ausprobieren → ③ Weiter üben
        html(kana_card_html(z.zeichen, unter, neu=True))
        text = f"💡 {z.merkhilfe}" if z.merkhilfe else ""
        if z.lesungen:
            text += f" Lesungen: **{z.lesungen}**."
        if reihe.hinweis:
            text += f" ℹ️ {reihe.hinweis}"
        sprich("hallo", f"Neues Zeichen: {z.zeichen} = {z.antwort}", text)
        zeichen_audio(z)
        st.caption(
            "So geht es weiter: Gleich kommt **eine kurze Aufgabe zu genau diesem Zeichen**"
            + ("" if z.ist_kanji else " (du hörst es und wählst es aus)")
            + ". Danach mischt es sich unter die anderen Zeichen und kommt immer wieder "
            "dran, bis es sitzt."
        )
        if st.button("Verstanden – kurz ausprobieren →", type="primary", width="stretch"):
            introduce_zeichen(s.saved.zeichen, z.zeichen)
            gelernt()
            save()
            # Keine zufällige nächste Aufgabe, sondern eine zu GENAU diesem Zeichen.
            naechste_zeichen_aufgabe(pool, alle, z.zeichen)
            s.zeichen_task = make_erste_uebung(z, alle, s.rng)
            st.rerun()
        return

    # --- b) Antwort wurde gegeben -> Ergebnis zeigen ----------------------
    if s.zeichen_antwort is not None:
        erg = s.zeichen_antwort
        if task.direkt:
            lernschritte(1)
        html(kana_card_html(z.zeichen, f"**{z.antwort}**"))
        if task.direkt and erg["richtig"]:
            titel, stimmung = "Gut erkannt! すごい！", "froh"
            text = (
                _loesung_text(z) + " Damit es wirklich sitzt, kommt das Zeichen gleich "
                "zwischen den anderen noch ein paar Mal dran."
            )
        elif erg["richtig"]:
            titel, stimmung = "Richtig! すごい！", "froh"
            text = _loesung_text(z) + " "
            text += (
                "Mit Merkhilfe bleibt das Zeichen in seinem Fach."
                if s.zeichen_hilfe
                else f"Das Zeichen rückt in Fach {erg['fach']}."
            )
        else:
            titel = "Jetzt weißt du es!" if erg["weiss"] else "Leider nicht ganz"
            stimmung = "denkt" if erg["weiss"] else "traurig"
            text = "" if erg["weiss"] else f"Du hast „{erg['gewaehlt']}“ geantwortet. "
            text += _loesung_text(z)
            if z.merkhilfe:
                text += f" 💡 {z.merkhilfe}"
            text += (
                " Kein Problem – das Zeichen kommt gleich noch einmal."
                if task.direkt
                else " Das Zeichen kommt zurück in Fach 1."
            )
        sprich(stimmung, titel, text)
        zeichen_audio(z)
        weiter = "Weiter üben →" if task.direkt else "Weiter →"
        if st.button(weiter, type="primary", width="stretch"):
            naechste_zeichen_aufgabe(pool, alle, z.zeichen)
            st.rerun()
        return

    # --- c) Aufgabe stellen ------------------------------------------------
    if task.direkt:
        lernschritte(1)
    _frage_und_karte(task, z)
    if task.art == ART_EINGABE:
        with st.form(key=f"zeichen_form_{nr}", border=False):
            eingabe = st.text_input(
                "Bedeutung (Deutsch)" if z.ist_kanji else "Umschrift in Romaji",
                key=f"zeichen_eingabe_{nr}",
                autocomplete="off",
                placeholder="z. B. Berg" if z.ist_kanji else "z. B. ka",
            )
            k1, k2 = st.columns(2)
            pruefen = k1.form_submit_button("Prüfen ✓", type="primary", width="stretch")
            weiss = k2.form_submit_button("Weiß ich nicht", width="stretch")
        if pruefen or weiss:
            zeichen_beantworten(
                check_zeichen_answer(task, z, eingabe=eingabe), eingabe.strip(), weiss, station
            )
            st.rerun()
    else:
        auswahl = st.radio(
            "Antwort",
            options=range(len(task.optionen)),
            format_func=lambda i: task.optionen[i],
            index=None,
            horizontal=True,
            key=f"zeichen_wahl_{nr}",
            label_visibility="collapsed",
        )
        k1, k2 = st.columns(2)
        if k1.button("Prüfen ✓", type="primary", width="stretch", key=f"zeichen_pruefen_{nr}"):
            gewaehlt = task.optionen[auswahl] if auswahl is not None else ""
            zeichen_beantworten(
                check_zeichen_answer(task, z, auswahl=auswahl), gewaehlt, False, station
            )
            st.rerun()
        if k2.button("Weiß ich nicht", width="stretch", key=f"zeichen_weiss_{nr}"):
            zeichen_beantworten(False, "", True, station)
            st.rerun()

    if z.merkhilfe and st.button(
        "💡 Merkhilfe", disabled=s.zeichen_hilfe, key=f"zeichen_hilfe_{nr}"
    ):
        s.zeichen_hilfe = True
        st.rerun()
    if s.zeichen_hilfe:
        sprich("denkt", "Merkhilfe", z.merkhilfe)
    if s.zeichen_hinweis:
        sprich("denkt", "Noch keine Antwort", s.zeichen_hinweis)


# ---------------------------------------------------------------------------
# Seite: Test
# ---------------------------------------------------------------------------


def page_test() -> None:
    d, s = daten(), st.session_state
    station = d.stations_by_id[s.test_station]
    aufgaben = s.test_aufgaben
    gesamt = len(aufgaben)

    # --- Ende des Tests ----------------------------------------------------
    if s.test_index >= gesamt:
        bestanden = ist_bestanden(s.test_richtig, gesamt)
        if bestanden and station.id not in s.saved.tests:
            s.saved.tests.add(station.id)
            log_attempt(s.saved, station.id, "bestanden", s.test_richtig, art="test")
            save()
            st.balloons()
        if bestanden:
            sprich(
                "froh", "やった！ Test bestanden!", f"**{s.test_richtig} von {gesamt}** richtig."
            )
            station_fertig_auswahl(
                f"„{station.titel}“ bestanden!",
                "Die nächste Station ist jetzt frei.",
                "🔁 Test wiederholen",
                lambda: start_test(station.id),
            )
            return
        else:
            sprich(
                "denkt",
                "Noch nicht ganz …",
                f"**{s.test_richtig} von {gesamt}** richtig. Zum Bestehen brauchst du "
                f"{round(TEST_BESTEHEN * gesamt)}. "
                "Übe die Zeichen noch etwas und versuch es nochmal!",
            )
        c1, c2 = st.columns(2)
        if c1.button("Nochmal versuchen 🔁", type="primary", width="stretch"):
            start_test(station.id)
            st.rerun()
        if c2.button("Zum Lernpfad", width="stretch"):
            gehe_zu("pfad")
        return

    # --- Eine Frage -------------------------------------------------------------
    task = aufgaben[s.test_index]
    z = d.zeichen_by_char[task.zeichen]
    st.progress(
        s.test_index / gesamt, text=f"{station.titel} · Frage {s.test_index + 1} von {gesamt}"
    )
    _frage_und_karte(task, z)

    if s.test_antwort is None:
        auswahl = st.radio(
            "Antwort",
            options=range(len(task.optionen)),
            format_func=lambda i: task.optionen[i],
            index=None,
            horizontal=True,
            key=f"test_{s.test_nr}_{s.test_index}",
            label_visibility="collapsed",
        )
        if st.button("Prüfen ✓", type="primary", width="stretch"):
            if auswahl is None:
                st.warning("Bitte wähle zuerst eine Antwort aus.")
            else:
                richtig = check_zeichen_answer(task, z, auswahl=auswahl)
                s.test_richtig += int(richtig)
                s.test_antwort = (richtig, task.optionen[auswahl])
                st.rerun()
        return

    richtig, gewaehlt = s.test_antwort
    if richtig:
        sprich("froh", "Richtig!", _loesung_text(z))
    else:
        sprich("traurig", "Leider falsch", f"Du hast „{gewaehlt}“ gewählt. {_loesung_text(z)}")
    if st.button("Weiter →", type="primary", width="stretch"):
        s.test_index += 1
        s.test_antwort = None
        st.rerun()

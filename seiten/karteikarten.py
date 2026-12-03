"""Karteikarten: mit Abfrage (die App prüft) oder mit Selbstbewertung.

Abfrage je Richtung:
    Japanisch → Deutsch: Bedeutung auf Deutsch EINTIPPEN
    Deutsch → Japanisch: das Wort aus ZEICHENBLÖCKEN bauen (keine japanische
                         Tastatur nötig)
"""

from __future__ import annotations

import streamlit as st

from arigato.bloecke import check_blocks, make_blocks
from arigato.content import Word
from arigato.eingabe import Treffer, hat_inhalt, pruefe_bedeutung
from arigato.flashcards import box_counts, box_of, next_card, rate_card
from arigato.path import unlocked_word_ids
from arigato.render import faecher_html, flashcard_html
from arigato.storage import log_attempt
from seiten.gemeinsam import (
    audio,
    bloecke_baukasten,
    daten,
    gelernt,
    html,
    save,
    sprich,
    statuses,
    zerlegung_von,
)


def neue_karte(stapel: list[str], letzte: str | None) -> None:
    """Zieht die nächste Karte und setzt die Anzeige zurück."""
    s = st.session_state
    s.karte = next_card(s.saved.karteikarten, stapel, letzte, s.rng)
    s.umgedreht = False
    s.karte_ergebnis = None
    s.karte_nr += 1
    s.karte_bloecke = None


def karte_bewerten(word: Word, gewusst: bool) -> int:
    """Verschiebt die Karte, protokolliert den Versuch und speichert. Gibt das neue Fach zurück."""
    s = st.session_state
    fach = rate_card(s.saved.karteikarten, word.id, gewusst)
    log_attempt(s.saved, word.id, "richtig" if gewusst else "falsch", fach, art="karte")
    gelernt()
    save()
    return fach


def page_flashcards() -> None:
    d, s = daten(), st.session_state
    sprich(
        "hallo",
        "Karteikarten",
        "Japanisch → Deutsch: **Bedeutung eintippen**. Deutsch → Japanisch: **Wort aus "
        "Zeichenblöcken bauen**. Lieber ohne Abfrage? Dann wähle „Selbst bewerten“.",
    )

    alle = statuses()
    offen = [x.station for x in alle if x.freigeschaltet and x.station.woerter]
    if not offen:
        st.info(
            "Noch keine Wörter freigeschaltet. Lerne zuerst die Hiragana-Zeichen im Lernpfad – "
            "danach kommen die ersten Wörter."
        )
        return
    optionen = {"alle": "Alle freigeschalteten Wörter"}
    optionen.update({x.id: f"{x.symbol} {x.titel}" for x in offen})

    c1, c2 = st.columns(2)
    stapel_id = c1.selectbox("Stapel", options=list(optionen), format_func=optionen.get)
    richtung = c2.radio(
        "Richtung",
        options=["jp", "de"],
        horizontal=True,
        format_func={"jp": "Japanisch → Deutsch", "de": "Deutsch → Japanisch"}.get,
    )
    modus = st.segmented_control(
        "Modus",
        options=["abfrage", "selbst"],
        format_func={"abfrage": "✍️ Abfrage", "selbst": "🤔 Selbst bewerten"}.get,
        default="abfrage",
        required=True,
        key="karten_modus",
    )

    stapel = (
        unlocked_word_ids(alle)
        if stapel_id == "alle"
        else list(d.stations_by_id[stapel_id].woerter)
    )
    faecher = s.saved.karteikarten
    if s.karte not in stapel:
        neue_karte(stapel, None)

    word: Word = d.words_by_id[s.karte]
    # Die drei Fächer der Lernkartei – das Fach der aktuellen Karte ist hervorgehoben.
    html(faecher_html(box_counts(faecher, stapel), box_of(faecher, word.id)))
    with st.expander("ℹ️ Wie funktionieren die Fächer?"):
        st.markdown(
            "Jede Karte liegt in einem von drei Fächern:\n\n"
            "- **Fach 1 – Neu & schwierig:** neue Karten und Karten, die du nicht wusstest. "
            "Sie kommen am häufigsten dran.\n"
            "- **Fach 2 – Im Lernen:** Karten, die du schon einmal gewusst hast.\n"
            "- **Fach 3 – Sitzt:** Karten, die du mehrmals gewusst hast. Sie kommen am "
            "seltensten dran.\n\n"
            "Gewusst → ein Fach weiter. Nicht gewusst → zurück in Fach 1. "
            "Es kommt immer zuerst eine Karte aus dem niedrigsten Fach."
        )
    karte_neu = word.id not in faecher and s.karte_ergebnis is None
    frage = ""
    if modus == "abfrage":
        frage = (
            "Wie heißt das auf Japanisch? Baue das Wort aus den Zeichenblöcken."
            if richtung == "de"
            else "Was bedeutet das? Tippe die Bedeutung auf Deutsch."
        )
    html(
        flashcard_html(
            word, s.umgedreht, richtung, neu=karte_neu, frage=frage, zerlegung=zerlegung_von(word)
        )
    )
    if s.umgedreht or richtung == "jp":
        audio(word.lesung, "Wort anhören")

    # a) Die Antwort wurde schon geprüft -> Ergebnis zeigen.
    if s.karte_ergebnis is not None:
        ergebnis_zeigen(word)
        if st.button("Nächste Karte →", type="primary", width="stretch"):
            neue_karte(stapel, word.id)
            st.rerun()
        return

    # b) Abfrage
    if not s.umgedreht and modus == "abfrage":
        if richtung == "de":
            if s.karte_bloecke is None:
                s.karte_bloecke = make_blocks(
                    word, [d.words_by_id[w] for w in stapel] + list(d.course.words), s.rng
                )
            gebaut, pruefen, weiss = bloecke_baukasten(f"karte{s.karte_nr}", s.karte_bloecke)
            if pruefen and not gebaut:
                st.warning("Klicke zuerst Zeichenblöcke an – oder drücke „Weiß ich nicht“.")
            elif pruefen or weiss:
                richtig = bool(check_blocks(word, gebaut)) and not weiss
                abschliessen(word, richtig, gebaut, weiss, tippfehler=False)
                st.rerun()
        else:
            with st.form(key=f"karte_form_{s.karte_nr}", border=False):
                eingabe = st.text_input(
                    "Bedeutung (Deutsch)", key=f"karte_eingabe_{s.karte_nr}", autocomplete="off"
                )
                k1, k2 = st.columns(2)
                pruefen = k1.form_submit_button("Prüfen ✓", type="primary", width="stretch")
                weiss = k2.form_submit_button("Weiß ich nicht", width="stretch")
            if pruefen and not hat_inhalt(eingabe):
                st.warning("Tippe bitte zuerst eine Antwort ein – oder drücke „Weiß ich nicht“.")
            elif pruefen or weiss:
                treffer = None if weiss else pruefe_bedeutung(eingabe, word)
                abschliessen(
                    word, treffer is not None, eingabe.strip(), weiss, treffer == Treffer.TIPPFEHLER
                )
                st.rerun()
        return

    # c) Selbst bewerten: erst umdrehen …
    if not s.umgedreht:
        if st.button("Karte umdrehen 🔄", type="primary", width="stretch"):
            s.umgedreht = True
            st.rerun()
        return

    # d) … dann ehrlich einschätzen.
    st.caption("Sei ehrlich zu dir: Nur du weißt, ob du es wirklich wusstest!")
    b1, b2 = st.columns(2)
    if b1.button("😕 Nicht gewusst", width="stretch"):
        karte_bewerten(word, False)
        neue_karte(stapel, word.id)
        st.rerun()
    if b2.button("😊 Gewusst", type="primary", width="stretch"):
        karte_bewerten(word, True)
        neue_karte(stapel, word.id)
        st.rerun()


def abschliessen(word: Word, richtig: bool, eingabe: str, weiss: bool, tippfehler: bool) -> None:
    """Bewertet die Karte nach der Abfrage und dreht sie um."""
    s = st.session_state
    fach = karte_bewerten(word, richtig)
    s.karte_ergebnis = {
        "richtig": richtig,
        "eingabe": eingabe,
        "tippfehler": tippfehler,
        "weiss_nicht": weiss,
        "fach": fach,
    }
    s.umgedreht = True


def ergebnis_zeigen(word: Word) -> None:
    erg = st.session_state.karte_ergebnis
    loesung = f"**{word.wort}** ({word.romaji}) heißt **{word.bedeutung}**."
    tipp = f" 💡 {word.merkhilfe}" if word.merkhilfe else ""
    if erg["richtig"]:
        text = f"{loesung} Die Karte rückt in Fach {erg['fach']}."
        if erg["tippfehler"]:
            text += f" (Kleiner Tippfehler – richtig geschrieben: „{word.bedeutung}“.)"
        sprich("froh", "Richtig! すごい！", text)
    elif erg["weiss_nicht"]:
        sprich("denkt", "Jetzt weißt du es!", f"{loesung} Die Karte kommt zurück in Fach 1.{tipp}")
    else:
        sprich(
            "traurig",
            "Leider nicht ganz",
            f"Deine Antwort: „{erg['eingabe']}“. {loesung} Die Karte kommt zurück in Fach 1.{tipp}",
        )

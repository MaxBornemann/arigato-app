"""Tests der Lernregeln – laufen ohne Streamlit (CQ-02).

Starten mit:  pytest
"""

import random
from pathlib import Path

import pytest

from arigato.content import load_words
from arigato.learning import (
    WIEDERHOLUNG_ABSTAND,
    Ergebnis,
    Session,
    Task,
    WordProgress,
    aids_for_level,
    apply_answer,
    build_feedback,
    choose_next_task,
    classify_answer,
    classify_input,
    next_level,
)

INHALTE = Path(__file__).parent.parent / "data"


@pytest.fixture
def words():
    return load_words(INHALTE)


def beispiel_task(stufe: int = 0) -> Task:
    return Task(
        word_id="mizu", optionen=("Buch", "Wasser", "Katze", "Zug"), richtiger_index=1, stufe=stufe
    )


# --- Regel 1: Lesehilfen ---------------------------------------------------


def test_lesehilfen_je_stufe():
    assert aids_for_level(0).furigana and aids_for_level(0).romaji
    assert aids_for_level(1).furigana and not aids_for_level(1).romaji
    assert aids_for_level(2).on_demand and not aids_for_level(2).furigana
    hilfe3 = aids_for_level(3)
    assert not (hilfe3.furigana or hilfe3.romaji or hilfe3.on_demand)


def test_stufe_steigt_nur_ohne_hilfe():
    assert next_level(1, Ergebnis.RICHTIG) == 2
    assert next_level(1, Ergebnis.RICHTIG_MIT_HILFE) == 1


def test_stufe_sinkt_bei_fehler_und_bleibt_im_bereich():
    assert next_level(2, Ergebnis.FALSCH) == 1
    assert next_level(0, Ergebnis.FALSCH) == 0
    assert next_level(3, Ergebnis.RICHTIG) == 4  # finale Stufe „Selbst eingeben“
    assert next_level(4, Ergebnis.RICHTIG) == 4  # höher geht es nicht


# --- Finale Stufe 4: eigene Eingabe -------------------------------------------


def test_ab_stufe_4_wird_getippt(words):
    progress = {w.id: WordProgress(stufe=4, gesehen=3) for w in words}
    t = choose_next_task(Session(laenge=5), words, progress, random.Random(7))
    assert t.ist_eingabe and t.optionen == () and t.richtiger_index == -1
    # Auf Stufe 3 gibt es dagegen noch Multiple Choice.
    progress = {w.id: WordProgress(stufe=3, gesehen=3) for w in words}
    t = choose_next_task(Session(laenge=5), words, progress, random.Random(7))
    assert not t.ist_eingabe and len(t.optionen) == 4


def test_eingabe_auswerten(words):
    mizu = next(w for w in words if w.id == "mizu")
    assert classify_input(mizu, "Wasser", False) == Ergebnis.RICHTIG
    assert classify_input(mizu, " das wasser ", False) == Ergebnis.RICHTIG
    assert classify_input(mizu, "Wasser", True) == Ergebnis.RICHTIG_MIT_HILFE
    assert classify_input(mizu, "Feuer", False) == Ergebnis.FALSCH
    assert classify_input(mizu, "", False) == Ergebnis.LEER
    assert classify_input(mizu, "???", False) == Ergebnis.UNGUELTIG
    assert classify_input(mizu, "", False, weiss_nicht=True) == Ergebnis.UNBEKANNT


def test_feedback_bei_falscher_eingabe_nennt_eingabe(words):
    mizu = next(w for w in words if w.id == "mizu")
    task = Task(word_id="mizu", optionen=(), richtiger_index=-1, stufe=4, art="eingabe")
    fb = build_feedback(task, mizu, Ergebnis.FALSCH, None, eingabe="Feuer")
    assert "Feuer" in fb.text and "eingetippt" in fb.text and fb.stufe_neu == 3


# --- Neue Wörter --------------------------------------------------------------


def test_neues_wort_wird_erkannt_und_gemerkt(words):
    session = Session(laenge=5)
    t = choose_next_task(session, words, {}, random.Random(8))
    assert t.ist_neu  # noch nie geübt
    apply_answer(session, {}, t, build_feedback(t, words[0], Ergebnis.RICHTIG, None))
    assert session.neue_woerter == [t.word_id]
    progress = {t.word_id: WordProgress(gesehen=1)}
    t2 = choose_next_task(
        Session(laenge=5),
        [w for w in words if w.id == t.word_id],
        progress,
        random.Random(8),
        alle_woerter=words,
    )
    assert not t2.ist_neu


# --- Antwortverarbeitung (GF-03) ---------------------------------------------


def test_leere_und_ungueltige_eingabe():
    task = beispiel_task()
    assert classify_answer(task, None, False) == Ergebnis.LEER
    assert classify_answer(task, 99, False) == Ergebnis.UNGUELTIG
    assert classify_answer(task, -1, False) == Ergebnis.UNGUELTIG


def test_richtig_falsch_weiss_nicht():
    task = beispiel_task()
    assert classify_answer(task, 1, False) == Ergebnis.RICHTIG
    assert classify_answer(task, 1, True) == Ergebnis.RICHTIG_MIT_HILFE
    assert classify_answer(task, 0, False) == Ergebnis.FALSCH
    assert classify_answer(task, None, False, weiss_nicht=True) == Ergebnis.UNBEKANNT


def test_leere_eingabe_veraendert_nichts(words):
    task = beispiel_task()
    session, progress = Session(laenge=5), {}
    fb = build_feedback(task, words[0], Ergebnis.LEER, None)
    apply_answer(session, progress, task, fb)
    assert session.erledigt == 0 and progress == {}


def test_feedback_nennt_falsche_wahl_und_loesung(words):
    mizu = next(w for w in words if w.id == "mizu")
    fb = build_feedback(beispiel_task(), mizu, Ergebnis.FALSCH, 0)
    assert "Buch" in fb.text and "Wasser" in fb.text and mizu.merkhilfe in fb.text


# --- Regel 2: Wiederholung (GF-05) -------------------------------------------


def test_falsches_wort_kommt_nach_abstand_wieder(words):
    rng = random.Random(1)
    session, progress = Session(laenge=20), {}

    erstes = choose_next_task(session, words, progress, rng)
    fb = build_feedback(erstes, words[0], Ergebnis.FALSCH, None)
    apply_answer(session, progress, erstes, fb)

    # Danach WIEDERHOLUNG_ABSTAND andere Aufgaben richtig beantworten
    for _ in range(WIEDERHOLUNG_ABSTAND):
        t = choose_next_task(session, words, progress, rng)
        assert t.word_id != erstes.word_id
        apply_answer(session, progress, t, build_feedback(t, words[0], Ergebnis.RICHTIG, None))

    wiederholung = choose_next_task(session, words, progress, rng)
    assert wiederholung.word_id == erstes.word_id
    assert wiederholung.ist_wiederholung


def test_nie_zweimal_dasselbe_wort_hintereinander(words):
    rng = random.Random(2)
    session, progress = Session(laenge=30), {}
    for _ in range(30):
        t = choose_next_task(session, words, progress, rng)
        if session.gezeigt:
            assert t.word_id != session.gezeigt[-1]
        apply_answer(session, progress, t, build_feedback(t, words[0], Ergebnis.FALSCH, None))


def test_optionen_enthalten_richtige_antwort_genau_einmal(words):
    rng = random.Random(3)
    t = choose_next_task(Session(laenge=5), words, {}, rng)
    wort = next(w for w in words if w.id == t.word_id)
    assert len(t.optionen) == 4 and len(set(t.optionen)) == 4
    assert t.optionen[t.richtiger_index] == wort.bedeutung


def test_schwierige_woerter_zuerst(words):
    # Alle Wörter auf Stufe 3 außer "neko" -> "neko" kommt zuerst dran.
    progress = {w.id: WordProgress(stufe=3) for w in words}
    progress["neko"] = WordProgress(stufe=0)
    t = choose_next_task(Session(laenge=5), words, progress, random.Random(4))
    assert t.word_id == "neko"


def test_neue_sitzung_ist_frisch():
    a, b = Session(laenge=3), Session(laenge=3)
    a.wiederholungen["mizu"] = 1
    assert b.wiederholungen == {}

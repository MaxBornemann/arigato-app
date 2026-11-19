"""Tests für Lernpfad und Karteikarten – ohne Oberfläche."""

import random
from pathlib import Path

import pytest

from arigato.content import load_course
from arigato.flashcards import box_counts, next_card, rate_card
from arigato.learning import Session, WordProgress, choose_next_task
from arigato.path import FREISCHALT_STUFE, current_lesson, lesson_statuses, unlocked_word_ids

INHALTE = Path(__file__).parent.parent / "data" / "inhalte.json"


@pytest.fixture
def course():
    return load_course(INHALTE)


# --- Lernpfad ------------------------------------------------------------------


def test_am_anfang_ist_nur_lektion_1_frei(course):
    status = lesson_statuses(course.lessons, {})
    assert [s.freigeschaltet for s in status] == [True, False, False, False]
    assert current_lesson(status).lesson.id == "l1"


def test_lektion_2_wird_frei_wenn_alle_woerter_sicher(course):
    l1 = course.lessons[0]
    progress = {wid: WordProgress(stufe=FREISCHALT_STUFE) for wid in l1.woerter}
    status = lesson_statuses(course.lessons, progress)
    assert status[0].abgeschlossen and status[1].freigeschaltet
    assert not status[2].freigeschaltet
    assert current_lesson(status).lesson.id == "l2"


def test_ein_unsicheres_wort_blockiert_die_naechste_lektion(course):
    l1 = course.lessons[0]
    progress = {wid: WordProgress(stufe=3) for wid in l1.woerter}
    progress[l1.woerter[0]] = WordProgress(stufe=FREISCHALT_STUFE - 1)
    status = lesson_statuses(course.lessons, progress)
    assert not status[1].freigeschaltet
    assert status[0].sicher == len(l1.woerter) - 1


def test_ohne_vorherige_lektion_bleibt_gesperrt(course):
    # Lektion 2 ist gemeistert, Lektion 1 aber nicht -> Lektion 3 bleibt zu.
    progress = {wid: WordProgress(stufe=3) for wid in course.lessons[1].woerter}
    status = lesson_statuses(course.lessons, progress)
    assert not status[1].freigeschaltet and not status[2].freigeschaltet


def test_freigeschaltete_woerter(course):
    status = lesson_statuses(course.lessons, {})
    assert unlocked_word_ids(status) == list(course.lessons[0].woerter)


def test_lektion_hat_trotzdem_vier_optionen(course):
    # Eine Lektion hat nur 3 Wörter – die falschen Optionen kommen aus allen Wörtern.
    lektion = course.words_of(course.lessons[0])
    t = choose_next_task(
        Session(laenge=6), lektion, {}, random.Random(5), alle_woerter=list(course.words)
    )
    assert len(t.optionen) == 4 and t.word_id in course.lessons[0].woerter


# --- Karteikarten ----------------------------------------------------------------


def test_gewusst_rueckt_vor_nicht_gewusst_faellt_zurueck():
    faecher = {}
    assert rate_card(faecher, "mizu", True) == 2
    assert rate_card(faecher, "mizu", True) == 3
    assert rate_card(faecher, "mizu", True) == 3  # höchstens Fach 3
    assert rate_card(faecher, "mizu", False) == 1


def test_niedrigstes_fach_zuerst():
    faecher = {"a": 3, "b": 1, "c": 2}
    assert next_card(faecher, ["a", "b", "c"], None, random.Random(0)) == "b"


def test_nie_dieselbe_karte_direkt_hintereinander():
    faecher = {"a": 1, "b": 3}
    assert next_card(faecher, ["a", "b"], "a", random.Random(0)) == "b"
    # Nur eine Karte im Stapel: dann geht es nicht anders.
    assert next_card({}, ["a"], "a", random.Random(0)) == "a"


def test_leerer_stapel():
    with pytest.raises(ValueError):
        next_card({}, [], None, random.Random(0))


def test_faecher_zaehlen():
    assert box_counts({"a": 2}, ["a", "b"]) == {1: 1, 2: 1, 3: 0}

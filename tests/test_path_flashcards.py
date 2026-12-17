"""Tests für Lernpfad, Aligatos Wachstum und Karteikarten – ohne Oberfläche."""

import random
from pathlib import Path

import pytest

from arigato.content import load_course
from arigato.flashcards import box_counts, next_card, rate_card
from arigato.learning import Session, WordProgress, choose_next_task
from arigato.path import (
    FREISCHALT_STUFE,
    current_station,
    reihen_bis,
    station_statuses,
    stationen_bis_wachstum,
    unlocked_word_ids,
    wachstum,
    zeichen_noetig,
)
from arigato.zeichen import load_alle_zeichensaetze

DATEN = Path(__file__).parent.parent / "data"


@pytest.fixture(scope="module")
def course():
    return load_course(DATEN)


@pytest.fixture(scope="module")
def saetze():
    return load_alle_zeichensaetze(DATEN)


def zustand(course, saetze, fortschritt=None, zeichen=None, tests=None):
    return station_statuses(course, saetze, fortschritt or {}, zeichen or {}, tests or set())


def alle_zeichen_sicher(saetze, satz_id, reihen):
    return {z.zeichen: 3 for z in saetze[satz_id].zeichen_der_reihen(reihen)}


# --- Lernpfad ------------------------------------------------------------------------


def test_am_anfang_ist_nur_die_erste_station_frei(course, saetze):
    status = zustand(course, saetze)
    assert [s.freigeschaltet for s in status[:3]] == [True, False, False]
    assert current_station(status).station.id == "h-z1"


def test_zeichen_station_geschafft_wenn_alle_zeichen_sicher(course, saetze):
    zeichen = alle_zeichen_sicher(saetze, "hiragana", ["a"])
    status = zustand(course, saetze, zeichen=zeichen)
    assert status[0].abgeschlossen and status[1].freigeschaltet
    assert not status[2].freigeschaltet


def test_zeichen_station_achtzig_prozent_reichen(course, saetze):
    # 5 Vokale: 4 sicher (80 %) reichen, ein Zeichen darf noch im Lernen sein.
    zeichen = alle_zeichen_sicher(saetze, "hiragana", ["a"])
    zeichen["あ"] = 1
    status = zustand(course, saetze, zeichen=zeichen)
    assert status[0].abgeschlossen and status[1].freigeschaltet


def test_zeichen_station_braucht_achtzig_prozent_sicher(course, saetze):
    # 3 von 5 sicher (60 %) reichen nicht – „gelernt“ (Fach 2) zählt nicht.
    zeichen = alle_zeichen_sicher(saetze, "hiragana", ["a"])
    zeichen["あ"] = 1
    zeichen["い"] = 2
    status = zustand(course, saetze, zeichen=zeichen)
    assert not status[0].abgeschlossen and not status[1].freigeschaltet
    assert status[0].erledigt == 3


def test_geschaffte_zeichen_station_bleibt_geschafft(course, saetze):
    # Einmal geschafft (ID gespeichert) -> bleibt frei, auch wenn Zeichen zurückfallen.
    zeichen = {z.zeichen: 1 for z in saetze["hiragana"].zeichen_der_reihen(["a"])}
    status = zustand(course, saetze, zeichen=zeichen, tests={"h-z1"})
    assert status[0].abgeschlossen and status[1].freigeschaltet


def test_bestandener_test_zaehlt_fuer_die_stationen_davor(course, saetze):
    # Altes Konto: Zeichen nur in Fach 2, aber Test 1 bestanden -> Stationen 1–3 geschafft.
    zeichen = {z.zeichen: 2 for z in saetze["hiragana"].zeichen_der_reihen(["a", "ka", "sa"])}
    status = {s.station.id: s for s in zustand(course, saetze, zeichen=zeichen, tests={"h-t1"})}
    assert status["h-z1"].abgeschlossen and status["h-z3"].abgeschlossen
    assert status["h-z4"].freigeschaltet


@pytest.mark.parametrize(("gesamt", "noetig"), [(5, 4), (10, 8), (11, 9), (12, 10), (1, 1)])
def test_zeichen_noetig_rundet_auf(gesamt, noetig):
    assert zeichen_noetig(gesamt) == noetig


def test_test_station_wird_durch_bestehen_geschafft(course, saetze):
    zeichen = alle_zeichen_sicher(saetze, "hiragana", ["a", "ka", "sa", "ta", "na"])
    ohne = zustand(course, saetze, zeichen=zeichen)
    mit = zustand(course, saetze, zeichen=zeichen, tests={"h-t1"})
    index = next(i for i, s in enumerate(ohne) if s.station.id == "h-t1")
    assert ohne[index].freigeschaltet and not ohne[index].abgeschlossen
    assert mit[index].abgeschlossen and mit[index + 1].freigeschaltet


def test_alte_reihen_werden_weiter_geuebt(course):
    station = next(s for s in course.stationen if s.id == "h-z3")
    assert reihen_bis(course.stationen, station) == ["a", "ka", "sa", "ta", "na"]
    test = next(s for s in course.stationen if s.id == "h-t2")
    assert reihen_bis(course.stationen, test)[-1] == "wa"


def test_wort_station_geschafft_ab_freischaltstufe(course, saetze):
    station = next(s for s in course.stationen if s.id == "h-w1")
    fortschritt = {wid: WordProgress(stufe=FREISCHALT_STUFE, gesehen=2) for wid in station.woerter}
    status = {s.station.id: s for s in zustand(course, saetze, fortschritt=fortschritt)}
    assert status["h-w1"].abgeschlossen and status["h-w1"].neu == 0


def test_freigeschaltete_woerter(course, saetze):
    # Am Anfang sind nur Zeichen-Stationen offen -> noch keine Wörter
    assert unlocked_word_ids(zustand(course, saetze)) == []


def test_lektion_hat_trotzdem_vier_optionen(course):
    station = next(s for s in course.stationen if s.id == "h-w1")
    lektion = course.words_of(station)
    t = choose_next_task(
        Session(laenge=6), lektion, {}, random.Random(5), alle_woerter=list(course.words)
    )
    assert len(t.optionen) == 4 and t.word_id in station.woerter


# --- Aligatos Wachstum ------------------------------------------------------------------


def test_aligato_ist_am_anfang_ein_ei(course, saetze):
    status = zustand(course, saetze)
    assert wachstum(status) == 0 and stationen_bis_wachstum(status) == 1


def test_aligato_waechst_mit_dem_fortschritt(course, saetze):
    status = zustand(course, saetze, zeichen=alle_zeichen_sicher(saetze, "hiragana", ["a"]))
    assert wachstum(status) == 1  # eine Station geschafft -> Baby


def test_aligato_ist_reisebereit_wenn_alles_geschafft(course, saetze):
    fortschritt = {w.id: WordProgress(stufe=4, gesehen=5) for w in course.words}
    zeichen = {z.zeichen: 3 for satz in saetze.values() for z in satz.alle}
    tests = {s.id for s in course.stationen if s.typ == "test"}
    status = zustand(course, saetze, fortschritt, zeichen, tests)
    assert all(s.abgeschlossen for s in status)
    assert wachstum(status) == 5 and stationen_bis_wachstum(status) is None
    assert current_station(status) is None


# --- Karteikarten ----------------------------------------------------------------------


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

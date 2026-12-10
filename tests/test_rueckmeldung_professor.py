"""Tests zu den Rückmeldungen aus dem Test der Online-Version (Dezember):

- Die japanische Suche im Wortschatz grenzt die Liste wirklich ein.
- „Gemischt üben“ ohne freigeschaltete Wörter stürzt nicht ab.
- Nach der Vorstellung eines Zeichens kommt eine Aufgabe zu GENAU diesem Zeichen.
- Die Aussprache eines Zeichens enthält ein Beispielwort.

Alle Tests laufen ohne Streamlit (CQ-02).
"""

import random
from pathlib import Path

import pytest

from arigato.content import load_words
from arigato.eingabe import passt_zur_suche
from arigato.learning import Session, choose_next_task
from arigato.zeichen import (
    ART_ANTWORT_WAHL,
    ART_HOER_WAHL,
    aussprache_text,
    beispielwort,
    check_zeichen_answer,
    load_alle_zeichensaetze,
    make_erste_uebung,
    make_zeichen_task,
    rate_zeichen,
)

DATEN = Path(__file__).parent.parent / "data"


@pytest.fixture(scope="module")
def woerter():
    return load_words(DATEN)


@pytest.fixture(scope="module")
def saetze():
    return load_alle_zeichensaetze(DATEN)


def _zeichen(saetze, satz, zeichen):
    return next(z for z in saetze[satz].alle if z.zeichen == zeichen)


# --- Suche im Wortschatz ---------------------------------------------------------


def test_japanische_suche_grenzt_ein(woerter):
    treffer = [w.id for w in woerter if passt_zur_suche(w, "いただきます")]
    assert treffer == ["itadakimasu"]  # vorher: ALLE Wörter


def test_katakana_suche_findet_kaffee(woerter):
    treffer = [w.id for w in woerter if passt_zur_suche(w, "コーヒー")]
    assert treffer == ["koohii"]
    # Katakana und Hiragana zählen gleich
    assert [w.id for w in woerter if passt_zur_suche(w, "こーひー")] == ["koohii"]


def test_deutsche_und_romaji_suche(woerter):
    assert "koohii" in [w.id for w in woerter if passt_zur_suche(w, "Kaffee")]
    assert "itadakimasu" in [w.id for w in woerter if passt_zur_suche(w, "itadaki")]
    assert "koohii" in [w.id for w in woerter if passt_zur_suche(w, "kōhī")]


def test_leere_suche_zeigt_alles_und_unsinn_nichts(woerter):
    assert all(passt_zur_suche(w, "  ") for w in woerter)
    assert not any(passt_zur_suche(w, "???") for w in woerter)


# --- Gemischt üben ohne Wörter -----------------------------------------------------


def test_aufgabe_ohne_woerter_gibt_verstaendlichen_fehler():
    with pytest.raises(ValueError, match="keine Wörter"):
        choose_next_task(Session(laenge=5), [], {}, random.Random(0))


# --- Vorstellen -> Ausprobieren -----------------------------------------------------


def test_erste_uebung_ist_hoeraufgabe_zum_selben_zeichen(saetze):
    a = _zeichen(saetze, "hiragana", "あ")
    task = make_erste_uebung(a, saetze["hiragana"].alle, random.Random(1))
    assert task.zeichen == "あ"
    assert task.art == ART_HOER_WAHL and task.direkt
    assert task.optionen[task.richtiger_index] == "あ"
    assert check_zeichen_answer(task, a, auswahl=task.richtiger_index) is True


def test_erste_uebung_bei_kanji_fragt_bedeutung(saetze):
    berg = _zeichen(saetze, "kanji", "山")
    task = make_erste_uebung(berg, saetze["kanji"].alle, random.Random(1))
    assert task.art == ART_ANTWORT_WAHL and task.direkt


def test_erste_uebung_veraendert_fach_nicht():
    # In der App wird die direkte Aufgabe wie „mit Hilfe“ gewertet.
    faecher = {"あ": 1}
    assert rate_zeichen(faecher, "あ", richtig=True, hilfe=True) == 1


def test_keine_hoeraufgabe_bei_kanji(saetze):
    berg = _zeichen(saetze, "kanji", "山")
    for seed in range(40):
        task = make_zeichen_task(berg, {"山": 1}, saetze["kanji"].alle, random.Random(seed))
        assert task.art != ART_HOER_WAHL


def test_hoeraufgabe_ohne_gleich_klingende_zeichen(saetze):
    alle = saetze["hiragana"].alle
    ji = _zeichen(saetze, "hiragana", "じ")
    for seed in range(30):
        task = make_erste_uebung(ji, alle, random.Random(seed))
        assert "ぢ" not in task.optionen  # じ und ぢ klingen gleich


# --- Aussprache mit Beispielwort ----------------------------------------------------


def test_beispielwort_beginnt_moeglichst_mit_dem_zeichen(saetze, woerter):
    a = _zeichen(saetze, "hiragana", "あ")
    beispiel = beispielwort(a, woerter)
    assert beispiel is not None and beispiel.lesung.startswith("あ")


def test_katakana_bekommt_katakana_wort(saetze, woerter):
    ka = _zeichen(saetze, "katakana", "カ")
    assert beispielwort(ka, woerter).lesung.startswith("カ")


def test_aussprache_text(saetze, woerter):
    a = _zeichen(saetze, "hiragana", "あ")
    beispiel = beispielwort(a, woerter)
    assert aussprache_text(a, beispiel) == f"あ。{beispiel.lesung} の あ。"
    assert aussprache_text(a) == "あ。あ。"  # ohne Beispielwort: zweimal


def test_kein_beispielwort_bei_kanji(saetze, woerter):
    assert beispielwort(_zeichen(saetze, "kanji", "山"), woerter) is None

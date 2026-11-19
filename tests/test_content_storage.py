"""Tests für Inhaltsprüfung, Speicherung und Darstellung."""

import json
from pathlib import Path

import pytest

from arigato.content import ContentError, load_words
from arigato.learning import WordProgress
from arigato.render import sentence_html
from arigato.storage import SavedData, load_progress, save_progress

INHALTE = Path(__file__).parent.parent / "data" / "inhalte.json"


def test_mitgelieferte_inhalte_sind_gueltig():
    words = load_words(INHALTE)
    assert len(words) >= 10
    # Schwerpunkt Gruppe 2: mindestens zwei Schriftsysteme
    assert len({w.schrift for w in words}) >= 2


def test_fehlende_datei_gibt_verstaendlichen_fehler(tmp_path):
    with pytest.raises(ContentError, match="nicht gefunden"):
        load_words(tmp_path / "gibtsnicht.json")


def test_kaputtes_json(tmp_path):
    datei = tmp_path / "inhalte.json"
    datei.write_text("{ kaputt", encoding="utf-8")
    with pytest.raises(ContentError, match="kein gültiges JSON"):
        load_words(datei)


def test_fehlendes_pflichtfeld(tmp_path):
    daten = json.loads(INHALTE.read_text(encoding="utf-8"))
    del daten["woerter"][0]["bedeutung"]
    datei = tmp_path / "inhalte.json"
    datei.write_text(json.dumps(daten), encoding="utf-8")
    with pytest.raises(ContentError, match="bedeutung"):
        load_words(datei)


def test_speichern_und_neu_laden(tmp_path):
    pfad = tmp_path / "fortschritt.json"
    daten = SavedData(
        fortschritt={"mizu": WordProgress(stufe=2, gesehen=3, richtig=2, falsch=1)},
        karteikarten={"pan": 3},
    )
    save_progress(pfad, daten)
    geladen = load_progress(pfad)  # simuliert einen Neustart der App
    assert geladen.fortschritt["mizu"] == WordProgress(stufe=2, gesehen=3, richtig=2, falsch=1)
    assert geladen.karteikarten == {"pan": 3}


def test_alte_datei_ohne_karteikarten(tmp_path):
    pfad = tmp_path / "fortschritt.json"
    pfad.write_text('{"version": 1, "fortschritt": {}, "versuche": []}', encoding="utf-8")
    assert load_progress(pfad).karteikarten == {}


def test_unbekanntes_wort_in_lektion(tmp_path):
    daten = json.loads(INHALTE.read_text(encoding="utf-8"))
    daten["lektionen"][0]["woerter"].append("gibtsnicht")
    datei = tmp_path / "inhalte.json"
    datei.write_text(json.dumps(daten), encoding="utf-8")
    with pytest.raises(ContentError, match="Unbekannte Wort-IDs"):
        load_words(datei)


def test_jedes_wort_hat_zeichen_zerlegung():
    for w in load_words(INHALTE):
        assert w.zeichen, w.id


def test_kaputte_fortschrittsdatei_wird_gesichert(tmp_path):
    pfad = tmp_path / "fortschritt.json"
    pfad.write_text("Unsinn", encoding="utf-8")
    geladen = load_progress(pfad)
    assert geladen.fortschritt == {} and geladen.warnung
    assert (tmp_path / "fortschritt.kaputt.json").exists()


def test_furigana_nur_wenn_gewuenscht():
    mizu = next(w for w in load_words(INHALTE) if w.id == "mizu")
    mit = sentence_html(mizu, furigana=True, romaji=True)
    ohne = sentence_html(mizu, furigana=False, romaji=False)
    assert "<rt>みず</rt>" in mit and "mizu" in mit
    assert "<rt>" not in ohne and "romaji" not in ohne
    assert 'class="ziel"' in ohne

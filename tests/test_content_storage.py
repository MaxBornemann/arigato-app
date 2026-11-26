"""Tests für Inhaltsprüfung, Speicherung und Darstellung."""

import json
import shutil
from pathlib import Path

import pytest

from arigato.content import ContentError, erkenne_schrift, load_course, load_words, parse_satz
from arigato.learning import WordProgress
from arigato.render import sentence_html
from arigato.storage import SavedData, load_progress, save_progress
from arigato.zeichen import load_alle_zeichensaetze

DATEN = Path(__file__).parent.parent / "data"


@pytest.fixture
def kopie(tmp_path):
    """Eine Kopie des Datenordners, die ein Test verändern darf."""
    ziel = tmp_path / "data"
    shutil.copytree(DATEN, ziel)
    return ziel


def aendere(datei: Path, aenderung) -> None:
    daten = json.loads(datei.read_text(encoding="utf-8"))
    aenderung(daten)
    datei.write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")


# --- Mitgelieferte Inhalte ---------------------------------------------------------


def test_mitgelieferte_inhalte_sind_gueltig():
    course = load_course(DATEN)
    zaehler = {}
    for w in course.words:
        zaehler[w.schrift] = zaehler.get(w.schrift, 0) + 1
    # Ziel aus dem Sprach-Prompt: viele Wörter in jeder Schrift
    assert len(course.words) >= 250
    assert zaehler["Hiragana"] >= 50
    assert zaehler["Katakana"] >= 50
    assert zaehler["Kanji"] + zaehler["Kombination"] >= 80


def test_zeichentabellen_vollstaendig():
    saetze = load_alle_zeichensaetze(DATEN)
    assert len(saetze["hiragana"].grundzeichen) == 46
    assert len(saetze["katakana"].grundzeichen) == 46
    assert len(saetze["kanji"].alle) >= 80


def test_alle_kanji_der_kanji_woerter_sind_in_der_liste():
    course = load_course(DATEN)
    kanji = {z.zeichen for z in load_alle_zeichensaetze(DATEN)["kanji"].alle}
    kapitel = next(k for k in course.kapitel if k.id == "kanji")
    for station in kapitel.stationen:
        for w in course.words_of(station) if station.woerter else []:
            for z in w.wort:
                if "一" <= z <= "鿿":
                    assert z in kanji, (w.id, z)


def test_zeichen_stationen_nennen_existierende_reihen():
    course = load_course(DATEN)
    saetze = load_alle_zeichensaetze(DATEN)
    for s in course.stationen:
        if s.typ == "zeichen":
            ids = {r.id for r in saetze[s.satz].reihen}
            assert set(s.reihen) <= ids, s.id


def test_jedes_wort_genau_einmal_im_lernpfad():
    course = load_course(DATEN)
    im_pfad = [wid for s in course.stationen for wid in s.woerter]
    assert len(im_pfad) == len(set(im_pfad))
    assert set(im_pfad) == {w.id for w in course.words}


def test_hiragana_kapitel_saetze_ohne_kanji():
    # Im Hiragana-Kapitel kennt man noch keine Kanji -> Sätze komplett in Kana.
    course = load_course(DATEN)
    kapitel = next(k for k in course.kapitel if k.id == "hiragana")
    for station in kapitel.stationen:
        for w in course.words_of(station) if station.woerter else []:
            assert not any("一" <= z <= "鿿" for seg in w.satz for z in seg.text), w.id


def test_pfad_beginnt_mit_hiragana_grundzeichen():
    course = load_course(DATEN)
    erste = course.stationen[0]
    assert erste.typ == "zeichen" and erste.satz == "hiragana" and erste.reihen == ("a",)


# --- Kurzschreibweise und Schrift-Erkennung -------------------------------------------


def test_kurzschrift_satz():
    segmente = parse_satz("<{食|た}べる>？")
    assert [(s.text, s.lesung, s.ziel) for s in segmente] == [
        ("食", "た", True),
        ("べる", None, True),
        ("？", None, False),
    ]


def test_kurzschrift_luecke_und_fehler():
    assert parse_satz("[[mizu]]をください。")[0].luecke == "mizu"
    with pytest.raises(ContentError):
        parse_satz("<みず をください。")


def test_schrift_erkennen():
    assert erkenne_schrift("ねこ") == "Hiragana"
    assert erkenne_schrift("コーヒー") == "Katakana"
    assert erkenne_schrift("駅") == "Kanji"
    assert erkenne_schrift("食べる") == "Kombination"


# --- Fehlerhafte Inhalte -------------------------------------------------------------


def test_fehlender_ordner_gibt_verstaendlichen_fehler(tmp_path):
    with pytest.raises(ContentError, match="keine Dateien"):
        load_words(tmp_path)


def test_kaputtes_json(kopie):
    (kopie / "woerter_hiragana.json").write_text("{ kaputt", encoding="utf-8")
    with pytest.raises(ContentError, match="kein gültiges JSON"):
        load_words(kopie)


def test_fehlendes_pflichtfeld(kopie):
    aendere(kopie / "woerter_hiragana.json", lambda d: d["woerter"][0].pop("bedeutung"))
    with pytest.raises(ContentError, match="bedeutung"):
        load_words(kopie)


def test_zielwort_passt_nicht(kopie):
    def falsch(d):
        d["woerter"][0]["satz"] = "<はい>、そうです。"  # erstes Wort ist こんにちは

    aendere(kopie / "woerter_hiragana.json", falsch)
    with pytest.raises(ContentError, match="passt nicht"):
        load_words(kopie)


def test_doppelte_bedeutung_wird_erkannt(kopie):
    def doppelt(d):
        d["woerter"][1]["bedeutung"] = d["woerter"][0]["bedeutung"]

    aendere(kopie / "woerter_hiragana.json", doppelt)
    with pytest.raises(ContentError, match="Doppelte Bedeutungen"):
        load_words(kopie)


def test_unbekanntes_wort_in_station(kopie):
    def fremd(d):
        station = next(s for s in d["kapitel"][0]["stationen"] if s["typ"] == "woerter")
        station["woerter"].append("gibtsnicht")

    aendere(kopie / "pfad.json", fremd)
    with pytest.raises(ContentError, match="Unbekannte Wort-IDs"):
        load_course(kopie)


def test_dialog_luecke_muss_zur_lektion_gehoeren(kopie):
    def fremd(d):
        station = next(s for s in d["kapitel"][0]["stationen"] if s.get("dialog"))
        station["dialog"]["zeilen"][0]["jp"] = "[[mizu]]！"

    aendere(kopie / "pfad.json", fremd)
    with pytest.raises(ContentError, match="gehören nicht zur Lektion"):
        load_course(kopie)


# --- Speichern --------------------------------------------------------------------------


def test_speichern_und_neu_laden(tmp_path):
    pfad = tmp_path / "fortschritt.json"
    daten = SavedData(
        fortschritt={"mizu": WordProgress(stufe=2, gesehen=3, richtig=2, falsch=1)},
        karteikarten={"pan": 3},
        zeichen={"あ": 3, "駅": 1},
        zeichen_reihen={"hiragana": ["a", "ka"]},
        tests={"h-t1"},
        lerntage={"2026-11-25", "2026-11-26"},
        einfuehrung_gesehen=True,
    )
    save_progress(pfad, daten)
    geladen = load_progress(pfad)  # simuliert einen Neustart der App
    assert geladen.fortschritt["mizu"] == WordProgress(stufe=2, gesehen=3, richtig=2, falsch=1)
    assert geladen.karteikarten == {"pan": 3}
    assert geladen.zeichen == {"あ": 3, "駅": 1}
    assert geladen.zeichen_reihen == {"hiragana": ["a", "ka"]}
    assert geladen.tests == {"h-t1"}
    assert geladen.lerntage == {"2026-11-25", "2026-11-26"}
    assert geladen.einfuehrung_gesehen


def test_alte_datei_version_3_wird_uebernommen(tmp_path):
    # Version 3 speicherte die Zeichen-Fächer noch unter "hiragana".
    pfad = tmp_path / "fortschritt.json"
    pfad.write_text(
        json.dumps(
            {
                "version": 3,
                "fortschritt": {"mizu": {"stufe": 3, "gesehen": 4, "richtig": 3, "falsch": 1}},
                "versuche": [{"zeit": "2026-11-20T10:00:00", "wort": "mizu"}],
                "hiragana": {"あ": 2},
            }
        ),
        encoding="utf-8",
    )
    geladen = load_progress(pfad)
    assert geladen.zeichen == {"あ": 2}
    assert geladen.lerntage == {"2026-11-20"}  # aus dem Protokoll abgelesen
    assert geladen.einfuehrung_gesehen  # wer schon geübt hat, braucht keine Einführung


def test_neue_nutzer_sehen_die_einfuehrung(tmp_path):
    assert not load_progress(tmp_path / "gibtsnicht.json").einfuehrung_gesehen


def test_kaputte_fortschrittsdatei_wird_gesichert(tmp_path):
    pfad = tmp_path / "fortschritt.json"
    pfad.write_text("Unsinn", encoding="utf-8")
    geladen = load_progress(pfad)
    assert geladen.fortschritt == {} and geladen.warnung
    assert (tmp_path / "fortschritt.kaputt.json").exists()


# --- Darstellung --------------------------------------------------------------------------


def test_furigana_nur_wenn_gewuenscht():
    mizu = next(w for w in load_words(DATEN) if w.id == "mizu")
    mit = sentence_html(mizu, furigana=True, romaji=True)
    ohne = sentence_html(mizu, furigana=False, romaji=False)
    assert "<rt>みず</rt>" in mit and "mizu" in mit
    assert "<rt>" not in ohne and "romaji" not in ohne
    assert 'class="ziel"' in ohne


def test_kana_wort_bekommt_romaji_ueber_dem_wort():
    inu = next(w for w in load_words(DATEN) if w.id == "inu")
    assert '<rt class="rt-romaji">inu</rt>' in sentence_html(inu, furigana=True, romaji=False)


def test_zielwort_aus_mehreren_teilen_wird_zusammen_markiert():
    taberu = next(w for w in load_words(DATEN) if w.id == "taberu")
    html = sentence_html(taberu, furigana=True, romaji=False)
    assert html.count('class="ziel"') == 1 and "<rt>た</rt>" in html


def test_satz_lesung_fuer_die_sprachausgabe():
    mizu = next(w for w in load_words(DATEN) if w.id == "mizu")
    assert mizu.satz_lesung == "みずをください。"

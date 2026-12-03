"""Tests für: Eingabe prüfen, Streak & Aligatos Laune, Statistik, Memory, Zeichen lernen,
Zeichenblöcke, Lektions-Ablauf mit Dialog und das Lexikon (Fragenfeld).

Alle Tests laufen ohne Streamlit (CQ-02).
"""

import random
from datetime import date
from pathlib import Path

import pytest

from arigato.bloecke import check_blocks, make_blocks, split_bloecke, zerlegung
from arigato.content import load_course, load_words
from arigato.eingabe import (
    Treffer,
    normalisiere_romaji,
    pruefe_bedeutung,
    pruefe_lesung,
    tippabstand,
)
from arigato.learning import (
    ART_BLOECKE,
    ART_HOEREN,
    Ergebnis,
    Session,
    WordProgress,
    choose_next_task,
    classify_blocks,
)
from arigato.lektion import (
    SCHRITT_DIALOG,
    SCHRITT_MEMORY,
    anzahl_wort_aufgaben,
    build_plan,
    check_dialog,
)
from arigato.lexikon import load_lexikon, suche, suchwoerter
from arigato.memory import ERSTE_KARTE, IGNORIERT, KEIN_PAAR, PAAR, choose_pairs, flip, new_game
from arigato.statistik import (
    aktivitaet,
    aktueller_streak,
    aligato_laune,
    berechne_statistik,
    laengster_streak,
    notiere_lerntag,
)
from arigato.zeichen import (
    ART_EINGABE,
    ART_VORSTELLEN,
    NEU_GLEICHZEITIG,
    ZeichenTask,
    auto_reihen,
    check_zeichen_answer,
    choose_zeichen,
    ist_bestanden,
    load_alle_zeichensaetze,
    make_test,
    make_zeichen_task,
    rate_zeichen,
    status_counts,
)

DATEN = Path(__file__).parent.parent / "data"


@pytest.fixture(scope="module")
def words():
    return {w.id: w for w in load_words(DATEN)}


@pytest.fixture(scope="module")
def saetze():
    return load_alle_zeichensaetze(DATEN)


# --- Eigene Eingabe: deutsche Bedeutung ----------------------------------------


def test_bedeutung_ist_tolerant_bei_schreibweise(words):
    assert pruefe_bedeutung("Hund", words["inu"]) == Treffer.GENAU
    assert pruefe_bedeutung("  der hund! ", words["inu"]) == Treffer.GENAU
    assert pruefe_bedeutung("Lehrerin", words["sensei"]) == Treffer.GENAU  # Teil von „/“
    assert pruefe_bedeutung("wie viel", words["ikura"]) == Treffer.GENAU  # Klammer freiwillig
    assert pruefe_bedeutung("Dankeschön", words["arigatou"]) == Treffer.GENAU  # Alternative


def test_tippfehler_nur_bei_langen_woertern(words):
    assert pruefe_bedeutung("Bahnhoff", words["eki"]) == Treffer.TIPPFEHLER
    # Kurze Wörter: kein Tippfehler-Bonus, sonst wäre „Tisch“ richtig für „Fisch“.
    assert pruefe_bedeutung("Tisch", words["sakana"]) is None


def test_tippabstand():
    assert tippabstand("wassr", "wasser") == 1
    assert tippabstand("", "abc") == 3


# --- Eigene Eingabe: japanische Lesung -----------------------------------------


def test_lesung_in_romaji_hiragana_und_katakana(words):
    assert pruefe_lesung("mizu", words["mizu"])
    assert pruefe_lesung("みず", words["mizu"])
    assert pruefe_lesung("水", words["mizu"])
    assert pruefe_lesung("こーひー", words["koohii"])  # Katakana in Hiragana getippt
    assert pruefe_lesung("kōhī", words["koohii"])
    assert not pruefe_lesung("neko", words["mizu"])


def test_romaji_varianten_zaehlen_gleich():
    assert normalisiere_romaji("arigatou") == normalisiere_romaji("arigato")
    assert normalisiere_romaji("shi") == normalisiere_romaji("si")
    assert normalisiere_romaji("Ocha") == normalisiere_romaji("otya")


# --- Lernstreak und Aligatos Laune -------------------------------------------------------


def test_streak_zaehlt_tage_in_folge_und_lebt_bis_mitternacht():
    tage = {"2026-11-24", "2026-11-25", "2026-11-26"}
    assert aktueller_streak(tage, date(2026, 11, 26)) == 3
    assert aktueller_streak({"2026-11-25"}, date(2026, 11, 26)) == 1
    assert aktueller_streak({"2026-11-24"}, date(2026, 11, 26)) == 0


def test_laengster_streak_und_neuer_lerntag():
    tage = {"2026-11-01", "2026-11-02", "2026-11-03", "2026-11-10"}
    assert laengster_streak(tage) == 3
    assert notiere_lerntag(tage, date(2026, 11, 11)) is True
    assert notiere_lerntag(tage, date(2026, 11, 11)) is False


def test_aligato_laune_haengt_am_streak():
    heute = date(2026, 11, 26)
    assert aligato_laune(set(), heute) == "hallo"
    assert aligato_laune({"2026-11-26"}, heute) == "froh"
    assert aligato_laune({"2026-11-25"}, heute) == "wartet"
    assert aligato_laune({"2026-11-23"}, heute) == "krank"
    assert aligato_laune({"2026-11-20"}, heute) == "abgereist"


# --- Statistik ---------------------------------------------------------------------------


def test_gesamtstatistik(words):
    progress = {
        "inu": WordProgress(stufe=4, gesehen=5, richtig=5, falsch=0),
        "mizu": WordProgress(stufe=1, gesehen=3, richtig=1, falsch=2),
    }
    stat = berechne_statistik(list(words.values()), progress)
    assert stat.begonnen == 2 and stat.gemeistert == 1 and stat.sicher == 1
    assert stat.trefferquote == 0.75 and stat.schwierigste[0] == ("mizu", 2)
    assert sum(s.gesamt for s in stat.pro_schrift) == len(words)


def test_aktivitaet_beginnt_am_ersten_lerntag():
    # Heute zum ersten Mal gelernt -> nur heute, keine leeren Tage davor
    heute = date(2026, 11, 26)
    versuche = [{"zeit": "2026-11-26T09:00:00"}, {"zeit": "2026-11-26T09:01:00"}]
    assert aktivitaet(versuche, heute) == [("2026-11-26", 2)]
    # Lücken zwischen zwei Lerntagen erscheinen mit 0
    versuche.append({"zeit": "2026-11-24T08:00:00"})
    assert aktivitaet(versuche, heute) == [("2026-11-24", 1), ("2026-11-25", 0), ("2026-11-26", 2)]
    # Höchstens die letzten `tage` Tage, und ohne Antworten eine leere Liste
    assert len(aktivitaet([{"zeit": "2026-10-01T08:00:00"}], heute, tage=14)) == 14
    assert aktivitaet([], heute) == []


# --- Memory -------------------------------------------------------------------------------


def test_memory_paar_finden():
    game = new_game([("a", "あ", "a"), ("i", "い", "i")], random.Random(1))
    pos_a = [i for i, k in enumerate(game.karten) if k.paar_id == "a"]
    pos_i = [i for i, k in enumerate(game.karten) if k.paar_id == "i"]
    assert flip(game, pos_a[0]) == ERSTE_KARTE
    assert flip(game, pos_a[0]) == IGNORIERT
    assert flip(game, pos_i[0]) == KEIN_PAAR
    assert flip(game, pos_a[0]) == ERSTE_KARTE  # falsche Karten werden wieder umgedreht
    assert flip(game, pos_a[1]) == PAAR
    flip(game, pos_i[0])
    assert flip(game, pos_i[1]) == PAAR
    assert game.fertig and game.zuege == 3


def test_memory_ueberspringt_doppelte_texte():
    paare = choose_pairs(
        [("じ", "じ", "ji"), ("ぢ", "ぢ", "ji"), ("か", "か", "ka")], random.Random(0)
    )
    assert len(paare) == 2


# --- Zeichen lernen (Hiragana, Katakana, Kanji) --------------------------------------------


def test_neue_zeichen_werden_zuerst_vorgestellt(saetze):
    hira = saetze["hiragana"]
    pool = hira.zeichen_der_reihen(["a"])
    z = choose_zeichen(pool, {}, None, random.Random(0))
    assert z.zeichen == "あ"
    assert make_zeichen_task(z, {}, hira.alle, random.Random(0)).art == ART_VORSTELLEN


def test_nicht_zu_viele_neue_zeichen_gleichzeitig(saetze):
    pool = saetze["katakana"].zeichen_der_reihen(["a", "ka"])
    faecher = {z.zeichen: 1 for z in pool[:NEU_GLEICHZEITIG]}
    rng = random.Random(0)
    for _ in range(20):
        assert choose_zeichen(pool, faecher, None, rng).zeichen in faecher


def test_reihen_kommen_automatisch_dazu(saetze):
    hira = saetze["hiragana"]
    assert auto_reihen(hira, {}) == ["a"]
    gelernt = {z.zeichen: 2 for z in hira.zeichen_der_reihen(["a"])}
    assert auto_reihen(hira, gelernt) == ["a", "ka"]  # alte Reihe bleibt dabei


def test_zeichen_antwort_kana_und_kanji(saetze):
    shi = next(z for z in saetze["hiragana"].alle if z.zeichen == "し")
    task = ZeichenTask(zeichen="し", art=ART_EINGABE)
    assert check_zeichen_answer(task, shi, eingabe="si") is True
    assert check_zeichen_answer(task, shi, eingabe=" ") is None
    yama = next(z for z in saetze["kanji"].alle if z.zeichen == "山")
    assert check_zeichen_answer(ZeichenTask("山", ART_EINGABE), yama, eingabe="Berg") is True
    tsuchi = next(z for z in saetze["kanji"].alle if z.zeichen == "地")
    assert check_zeichen_answer(ZeichenTask("地", ART_EINGABE), tsuchi, eingabe="Boden") is True


def test_faecher_und_merkhilfe():
    faecher = {"し": 1}
    assert rate_zeichen(faecher, "し", richtig=True, hilfe=False) == 2
    assert rate_zeichen(faecher, "し", richtig=True, hilfe=True) == 2
    assert rate_zeichen(faecher, "し", richtig=False, hilfe=False) == 1


def test_auswahl_hat_keine_doppelt_richtige_antwort(saetze):
    alle = saetze["hiragana"].alle
    ji = next(z for z in alle if z.zeichen == "じ")
    for seed in range(30):
        task = make_zeichen_task(ji, {"じ": 2}, alle, random.Random(seed))
        if task.optionen:
            assert "ぢ" not in task.optionen and task.optionen.count("ji") <= 1


def test_zeichen_test(saetze):
    pool = saetze["hiragana"].zeichen_der_reihen(["a", "ka"])
    aufgaben = make_test(pool, saetze["hiragana"].alle, random.Random(1))
    assert len(aufgaben) == 10 and all(len(a.optionen) == 4 for a in aufgaben)
    assert ist_bestanden(8, 10) and not ist_bestanden(7, 10)


def test_status_zaehlen(saetze):
    pool = saetze["hiragana"].zeichen_der_reihen(["a"])
    assert status_counts(pool, {"あ": 3, "い": 1}) == {"neu": 3, "lernen": 1, "sicher": 1}


# --- Zeichenblöcke --------------------------------------------------------------------------


def test_bloecke_zerlegen():
    assert split_bloecke("ちょっと") == ["ちょ", "っ", "と"]
    assert split_bloecke("コーヒー") == ["コー", "ヒー"]
    assert split_bloecke("電車") == ["電", "車"]


def test_bloecke_aufgabe(words):
    densha = words["densha"]
    bloecke = make_blocks(densha, list(words.values()), random.Random(0))
    assert "電" in bloecke and "車" in bloecke and len(bloecke) == 5
    assert check_blocks(densha, "電車") is True
    assert check_blocks(densha, "車電") is False
    assert classify_blocks(densha, "", False) == Ergebnis.LEER
    assert classify_blocks(densha, "電車", True) == Ergebnis.RICHTIG_MIT_HILFE


def test_zerlegung_automatisch(words, saetze):
    kana = {z.zeichen: z.antwort for k in ("hiragana", "katakana") for z in saetze[k].alle}
    kanji = {z.zeichen: z.antwort for z in saetze["kanji"].alle}
    assert zerlegung(words["ocha"], kana, kanji) == (("お", "o"), ("ちゃ", "cha"))
    assert zerlegung(words["densha"], kana, kanji)[0] == ("電", "Elektrizität")
    assert zerlegung(words["fooku"], kana, kanji)[0] == ("フォ", "fo")


def test_hoeren_und_bloecke_als_aufgabe(words):
    lektion = [words[i] for i in ("konnichiwa", "arigatou", "hai", "iie")]
    hoeren = choose_next_task(
        Session(laenge=5), lektion, {}, random.Random(2), list(words.values()), art=ART_HOEREN
    )
    wort = words[hoeren.word_id]
    assert hoeren.optionen[hoeren.richtiger_index] == wort.wort and len(hoeren.optionen) == 4
    bloecke = choose_next_task(
        Session(laenge=5), lektion, {}, random.Random(2), list(words.values()), art=ART_BLOECKE
    )
    assert bloecke.art == ART_BLOECKE and bloecke.richtiger_index == -1


# --- Ablauf einer Lektion und Dialog ---------------------------------------------------------


def test_aufgaben_wechseln_sich_ab():
    plan = build_plan(10, 6, mit_dialog=True)
    assert plan[-1] == SCHRITT_DIALOG and plan.count(SCHRITT_MEMORY) == 1
    assert anzahl_wort_aufgaben(plan) == 10
    assert {"lesen", "hoeren", "bloecke"} <= set(plan)
    # Gemischte Wiederholung: kein Memory, kein Dialog
    assert SCHRITT_MEMORY not in build_plan(8, 0, mit_dialog=False)


def test_dialog_pruefen():
    course = load_course(DATEN)
    station = next(s for s in course.stationen if s.id == "h-w1")
    luecken = station.dialog.luecken
    alles_richtig = check_dialog(station.dialog, list(luecken))
    assert alles_richtig.anzahl_richtig == alles_richtig.anzahl == len(luecken)
    einer_falsch = check_dialog(station.dialog, ["hai", *luecken[1:]])
    assert einer_falsch.anzahl_richtig == len(luecken) - 1


def test_jede_wort_lektion_hat_einen_dialog():
    course = load_course(DATEN)
    for station in course.stationen:
        if station.typ == "woerter":
            assert station.dialog is not None and station.dialog.luecken, station.id


# --- Lexikon (Fragenfeld) --------------------------------------------------------------------


def test_lexikon_findet_passende_eintraege():
    lexikon = load_lexikon(DATEN / "lexikon.json")
    assert suche(lexikon, "Wann benutze ich Katakana?")[0].id == "katakana"
    assert suche(lexikon, "Warum spricht man は als wa?")[0].id == "partikel"
    assert suche(lexikon, "kleines tsu")[0].id == "sokuon"
    assert suche(lexikon, "Notruf Polizei")[0].id == "notruf"
    assert suche(lexikon, "???") == []


def test_fuellwoerter_werden_ignoriert():
    assert suchwoerter("Was ist ein Kanji?") == ["kanji"]

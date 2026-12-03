"""Tests für Benutzerkonten, Speicherorte (lokal und online) und Darkmode-CSS.

Die Online-Datenbank wird hier nur NACHGESPIELT (FalscheDatenbank) – die Tests
brauchen also kein Internet und keinen Supabase-Zugang.
"""

import pytest

from arigato.konten import (
    hash_passwort,
    passwort_stimmt,
    pruefe_name,
    pruefe_passwort,
    schluessel,
)
from arigato.learning import WordProgress
from arigato.render import faecher_html
from arigato.speicherort import (
    KontoDaten,
    LokalerSpeicher,
    SpeicherError,
    SupabaseSpeicher,
    waehle_speicher,
)
from arigato.storage import MAX_VERSUCHE, SavedData, daten_aus_dict, daten_zu_dict
from arigato.styles import DUNKEL, HELL, css

# --- Namen und Passwörter ---------------------------------------------------------


def test_namensregeln():
    assert pruefe_name("Anna_2") is None
    assert pruefe_name("Jörg") is None
    assert pruefe_name("ab") is not None  # zu kurz
    assert pruefe_name("mit leerzeichen") is not None
    assert pruefe_name("x" * 21) is not None
    assert schluessel(" Anna ") == schluessel("anna") == "anna"


def test_passwortregeln():
    assert pruefe_passwort("geheim1") is None
    assert pruefe_passwort("kurz") is not None
    assert pruefe_passwort("geheim1", "geheim2") is not None  # Wiederholung falsch


def test_passwort_wird_nur_als_hash_gespeichert():
    salz, fingerabdruck = hash_passwort("geheim123")
    assert "geheim123" not in fingerabdruck
    assert passwort_stimmt("geheim123", salz, fingerabdruck)
    assert not passwort_stimmt("Geheim123", salz, fingerabdruck)
    # Gleiches Passwort, anderes Salz -> anderer Fingerabdruck
    assert hash_passwort("geheim123")[1] != fingerabdruck


# --- Lerndaten als Datenpaket --------------------------------------------------------


def test_datenpaket_hin_und_zurueck():
    daten = SavedData(
        fortschritt={"mizu": WordProgress(stufe=2, gesehen=3, richtig=2, falsch=1)},
        tests={"h-t1"},
        lerntage={"2026-12-01"},
        einfuehrung_gesehen=True,
    )
    zurueck = daten_aus_dict(daten_zu_dict(daten))
    assert zurueck.fortschritt == daten.fortschritt
    assert zurueck.tests == {"h-t1"} and zurueck.einfuehrung_gesehen


def test_protokoll_wird_gekuerzt():
    daten = SavedData(versuche=[{"zeit": "2026-12-01T10:00:00"}] * (MAX_VERSUCHE + 50))
    assert len(daten_zu_dict(daten)["versuche"]) == MAX_VERSUCHE


# --- Lokaler Speicher -----------------------------------------------------------------


def neues_konto(name="Anna", daten=None):
    salz, fingerabdruck = hash_passwort("geheim123")
    return KontoDaten(name, salz, fingerabdruck, daten or {})


def test_lokal_anlegen_laden_speichern(tmp_path):
    speicher = LokalerSpeicher(tmp_path)
    assert speicher.laden("anna") is None
    assert speicher.anlegen(neues_konto()) is True
    assert speicher.anlegen(neues_konto("ANNA")) is False  # Name schon vergeben
    speicher.daten_speichern("anna", {"tests": ["h-t1"]})
    konto = speicher.laden("Anna")
    assert konto.name == "Anna" and konto.daten == {"tests": ["h-t1"]}
    # Das Passwort steht nirgends in der Datei
    assert "geheim123" not in (tmp_path / "anna.json").read_text(encoding="utf-8")


def test_lokal_kaputte_datei(tmp_path):
    (tmp_path / "anna.json").write_text("Unsinn", encoding="utf-8")
    with pytest.raises(SpeicherError):
        LokalerSpeicher(tmp_path).laden("anna")


# --- Online-Speicher (Supabase), mit nachgespielter Datenbank --------------------------


class Antwort:
    def __init__(self, status_code, daten=None):
        self.status_code = status_code
        self._daten = daten

    def json(self):
        return self._daten


class FalscheDatenbank:
    """Spielt die Supabase-Schnittstelle nach: get, post und patch."""

    def __init__(self, offline=False):
        self.zeilen = {}
        self.offline = offline
        self.letzter_kopf = None

    def _name(self, adresse):
        return adresse.split("name=eq.")[1].split("&")[0]

    def get(self, adresse, headers, timeout):
        self._pruefe(headers)
        zeile = self.zeilen.get(self._name(adresse))
        return Antwort(200, [zeile] if zeile else [])

    def post(self, adresse, headers, timeout, json):
        self._pruefe(headers)
        if json["name"] in self.zeilen:
            return Antwort(409)
        self.zeilen[json["name"]] = json
        return Antwort(201)

    def patch(self, adresse, headers, timeout, json):
        self._pruefe(headers)
        self.zeilen[self._name(adresse)]["daten"] = json["daten"]
        return Antwort(204)

    def _pruefe(self, headers):
        if self.offline:
            raise ConnectionError("kein Internet")
        self.letzter_kopf = headers


def test_supabase_anlegen_laden_speichern():
    db = FalscheDatenbank()
    speicher = SupabaseSpeicher("https://abc.supabase.co/", "eyJgeheim", session=db)
    assert speicher.anlegen(neues_konto()) is True
    assert speicher.anlegen(neues_konto("anna")) is False
    speicher.daten_speichern("Anna", {"tests": ["h-t1"]})
    konto = speicher.laden("ANNA")
    assert konto.name == "Anna" and konto.daten == {"tests": ["h-t1"]}
    assert db.letzter_kopf["Authorization"] == "Bearer eyJgeheim"
    # Neuere Schlüssel („sb_secret_…“) nur im Feld „apikey“
    neu = SupabaseSpeicher("https://abc.supabase.co", "sb_secret_x", session=FalscheDatenbank())
    neu.laden("anna")
    assert neu.session.letzter_kopf["apikey"] == "sb_secret_x"
    assert "Authorization" not in neu.session.letzter_kopf


def test_supabase_ohne_internet_gibt_verstaendlichen_fehler():
    speicher = SupabaseSpeicher("https://abc.supabase.co", "geheim", session=FalscheDatenbank(True))
    with pytest.raises(SpeicherError, match="nicht erreichbar"):
        speicher.laden("anna")


def test_speicher_auswahl(tmp_path):
    assert isinstance(waehle_speicher(None, tmp_path), LokalerSpeicher)
    assert isinstance(waehle_speicher({}, tmp_path), LokalerSpeicher)
    online = waehle_speicher({"supabase": {"url": "https://abc.supabase.co", "key": "k"}}, tmp_path)
    assert isinstance(online, SupabaseSpeicher)


# --- Darstellung: Darkmode und Fächer -------------------------------------------------


def test_darkmode_hat_alle_farben():
    assert set(HELL) == set(DUNKEL)  # jede helle Farbe hat ein dunkles Gegenstück
    assert DUNKEL["papier"] in css(dunkel=True) and HELL["papier"] in css(dunkel=False)


def test_faecher_anzeige():
    html = faecher_html({1: 3, 2: 1, 3: 0}, aktuelles_fach=2)
    assert html.count('class="fach ') == 3 and "fach-2 aktiv" in html and "diese Karte" in html

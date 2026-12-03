"""Wo Konten und Lernfortschritt gespeichert werden: lokal ODER online.

Zwei „Speicher“ mit denselben drei Funktionen (laden, anlegen, daten_speichern):

    LokalerSpeicher   – eine JSON-Datei pro Konto im Ordner speicher/konten/.
                        Für das Entwickeln in PyCharm: läuft ohne Internet.
    SupabaseSpeicher  – eine Tabelle in der Online-Datenbank Supabase.
                        Für die Online-Version (Streamlit Community Cloud).
                        Nötig, weil Streamlit Cloud lokale Dateien bei jedem
                        Neustart löscht – Fortschritt ginge sonst verloren.

Welcher Speicher benutzt wird, entscheidet waehle_speicher(): Stehen in den
Streamlit-Secrets Zugangsdaten für Supabase, dann online, sonst lokal.

Gespeichert wird je Konto: Anzeigename, Salz, Passwort-Hash (nie das Passwort!)
und die Lerndaten als JSON (siehe storage.daten_zu_dict).

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from arigato.konten import schluessel

ZEITLIMIT = 10  # Sekunden, die wir höchstens auf die Online-Datenbank warten


class SpeicherError(Exception):
    """Speichern oder Laden hat nicht geklappt (z. B. keine Internetverbindung)."""


@dataclass
class KontoDaten:
    """Alles, was zu einem Konto gespeichert ist."""

    name: str  # Anzeigename, z. B. „Anna“ (der Schlüssel ist „anna“)
    salz: str
    passwort_hash: str
    daten: dict = field(default_factory=dict)  # Lernfortschritt (storage.daten_zu_dict)


# ---------------------------------------------------------------------------
# Lokal: eine Datei pro Konto
# ---------------------------------------------------------------------------


class LokalerSpeicher:
    """Speichert jedes Konto als JSON-Datei, z. B. speicher/konten/anna.json."""

    online = False
    beschreibung = "lokal auf diesem Rechner"

    def __init__(self, ordner: Path):
        self.ordner = ordner

    def _pfad(self, name: str) -> Path:
        return self.ordner / f"{schluessel(name)}.json"

    def laden(self, name: str) -> KontoDaten | None:
        """Lädt ein Konto – oder None, wenn es keins mit diesem Namen gibt."""
        pfad = self._pfad(name)
        if not pfad.exists():
            return None
        try:
            roh = json.loads(pfad.read_text(encoding="utf-8"))
            return KontoDaten(roh["name"], roh["salz"], roh["passwort_hash"], roh.get("daten", {}))
        except (json.JSONDecodeError, KeyError, TypeError) as err:
            raise SpeicherError(f"Die Kontodatei {pfad.name} ist beschädigt.") from err

    def anlegen(self, konto: KontoDaten) -> bool:
        """Legt ein neues Konto an. Gibt False zurück, wenn der Name schon vergeben ist."""
        self.ordner.mkdir(parents=True, exist_ok=True)
        try:
            # Modus "x" = nur anlegen, wenn die Datei noch NICHT existiert.
            with self._pfad(konto.name).open("x", encoding="utf-8") as datei:
                json.dump(_als_dict(konto), datei, ensure_ascii=False, indent=2)
        except FileExistsError:
            return False
        except OSError as err:
            raise SpeicherError(f"Das Konto konnte nicht angelegt werden: {err}") from err
        return True

    def daten_speichern(self, name: str, daten: dict) -> None:
        """Speichert den Lernfortschritt eines vorhandenen Kontos."""
        konto = self.laden(name)
        if konto is None:
            raise SpeicherError(f"Das Konto „{name}“ gibt es nicht.")
        konto.daten = daten
        pfad = self._pfad(name)
        tmp = pfad.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(_als_dict(konto), ensure_ascii=False, indent=2), "utf-8")
            tmp.replace(pfad)  # erst fertig schreiben, dann umbenennen -> keine halben Dateien
        except OSError as err:
            raise SpeicherError(f"Dein Fortschritt konnte nicht gespeichert werden: {err}") from err


def _als_dict(konto: KontoDaten) -> dict:
    return {
        "name": konto.name,
        "salz": konto.salz,
        "passwort_hash": konto.passwort_hash,
        "daten": konto.daten,
    }


# ---------------------------------------------------------------------------
# Online: Tabelle „nutzer“ in Supabase
# ---------------------------------------------------------------------------


class SupabaseSpeicher:
    """Speichert Konten in der Supabase-Tabelle „nutzer“ (Einrichtung: docs/ONLINE_STELLEN.md).

    Supabase bietet für jede Tabelle automatisch eine Web-Schnittstelle (REST).
    Wir schicken einfache Anfragen:
        GET   = Konto lesen,  POST = Konto anlegen,  PATCH = Fortschritt ändern
    Der geheime Schlüssel steht nur in den Streamlit-Secrets auf dem Server –
    der Browser der Nutzer*innen bekommt ihn nie zu sehen.
    """

    online = True
    beschreibung = "online (Supabase)"

    def __init__(self, url: str, key: str, session=None):
        """
        Args:
            url:     Projekt-Adresse, z. B. https://abcd.supabase.co
            key:     geheimer „service_role“-Schlüssel des Projekts
            session: wird nur in Tests ersetzt; sonst requests (Standard)
        """
        if session is None:
            import requests  # hier importiert, damit Tests ohne Internet laufen

            session = requests.Session()
        self.tabelle = url.rstrip("/") + "/rest/v1/nutzer"
        self.session = session
        self.kopf = {"apikey": key, "Content-Type": "application/json"}
        # Ältere Supabase-Schlüssel sind JWTs (beginnen mit „eyJ“) und gehören zusätzlich
        # ins Feld „Authorization“. Neuere Schlüssel („sb_secret_…“) nur ins Feld „apikey“.
        if key.startswith("eyJ"):
            self.kopf["Authorization"] = f"Bearer {key}"

    def _anfrage(self, methode: str, adresse: str, **extra):
        """Schickt eine Anfrage und wandelt Netzwerkprobleme in SpeicherError um."""
        try:
            antwort = getattr(self.session, methode)(
                adresse,
                headers={**self.kopf, **extra.pop("headers", {})},
                timeout=ZEITLIMIT,
                **extra,
            )
        except Exception as err:  # z. B. keine Internetverbindung, Zeitüberschreitung
            raise SpeicherError(
                "Die Online-Datenbank ist gerade nicht erreichbar. Bitte versuch es gleich nochmal."
            ) from err
        return antwort

    def _filter(self, name: str) -> str:
        return f"{self.tabelle}?name=eq.{quote(schluessel(name))}"

    def laden(self, name: str) -> KontoDaten | None:
        antwort = self._anfrage(
            "get", self._filter(name) + "&select=anzeigename,salz,passwort_hash,daten"
        )
        if antwort.status_code != 200:
            raise SpeicherError(f"Laden fehlgeschlagen (Fehlercode {antwort.status_code}).")
        zeilen = antwort.json()
        if not zeilen:
            return None
        z = zeilen[0]
        return KontoDaten(z["anzeigename"], z["salz"], z["passwort_hash"], z.get("daten") or {})

    def anlegen(self, konto: KontoDaten) -> bool:
        antwort = self._anfrage(
            "post",
            self.tabelle,
            headers={"Prefer": "return=minimal"},
            json={
                "name": schluessel(konto.name),
                "anzeigename": konto.name,
                "salz": konto.salz,
                "passwort_hash": konto.passwort_hash,
                "daten": konto.daten,
            },
        )
        if antwort.status_code == 409:  # 409 = gibt es schon (doppelter Name)
            return False
        if antwort.status_code not in (200, 201, 204):
            raise SpeicherError(
                f"Das Konto konnte nicht angelegt werden (Fehlercode {antwort.status_code})."
            )
        return True

    def daten_speichern(self, name: str, daten: dict) -> None:
        antwort = self._anfrage(
            "patch",
            self._filter(name),
            headers={"Prefer": "return=minimal"},
            json={"daten": daten, "geaendert": datetime.now(timezone.utc).isoformat()},
        )
        if antwort.status_code not in (200, 204):
            raise SpeicherError(
                "Dein Fortschritt konnte nicht gespeichert werden "
                f"(Fehlercode {antwort.status_code})."
            )


# ---------------------------------------------------------------------------
# Auswahl
# ---------------------------------------------------------------------------


def waehle_speicher(secrets: Mapping | None, lokaler_ordner: Path):
    """Online-Speicher, wenn Supabase-Zugangsdaten vorhanden sind – sonst lokal.

    Args:
        secrets:        die Streamlit-Secrets (oder None, wenn es keine gibt)
        lokaler_ordner: Ordner für die lokalen Kontodateien
    """
    supabase = (secrets or {}).get("supabase") if secrets is not None else None
    if supabase and supabase.get("url") and supabase.get("key"):
        return SupabaseSpeicher(supabase["url"], supabase["key"])
    return LokalerSpeicher(lokaler_ordner)

"""Benutzerkonten: Regeln für Namen und Passwörter – und sicheres Speichern.

Regeln (bitte so im Bericht dokumentieren):
    - Benutzername: 3–20 Zeichen, nur Buchstaben, Ziffern, „-“ und „_“.
      Groß-/Kleinschreibung ist beim Anmelden egal („Anna“ = „anna“).
    - Passwort: mindestens 6 Zeichen.
    - Das Passwort wird NIE gespeichert. Gespeichert wird nur ein „Hash“:
      eine Art Fingerabdruck, aus dem man das Passwort nicht zurückrechnen kann.
      Wir benutzen PBKDF2 (ein Standardverfahren) mit einem zufälligen „Salz“
      je Konto und 200.000 Wiederholungen – das macht Ausprobieren sehr langsam.
    - Beim Anmelden wird das eingegebene Passwort genauso verarbeitet und der
      Fingerabdruck verglichen.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets

NAME_MIN, NAME_MAX = 3, 20
PASSWORT_MIN = 6
WIEDERHOLUNGEN = 200_000  # je mehr, desto langsamer das Ausprobieren für Angreifer

_ERLAUBT = re.compile(r"^[A-Za-zÄÖÜäöüß0-9_-]+$")


def schluessel(name: str) -> str:
    """Der interne Schlüssel eines Kontos: klein geschrieben, ohne Leerzeichen.

    So zählen „Anna“ und „anna“ als dasselbe Konto.
    """
    return name.strip().lower()


def pruefe_name(name: str) -> str | None:
    """Prüft einen Benutzernamen.

    Returns:
        None, wenn er in Ordnung ist – sonst eine verständliche Fehlermeldung.
    """
    name = name.strip()
    if not NAME_MIN <= len(name) <= NAME_MAX:
        return f"Der Benutzername muss {NAME_MIN} bis {NAME_MAX} Zeichen lang sein."
    if not _ERLAUBT.match(name):
        return "Erlaubt sind nur Buchstaben, Ziffern, „-“ und „_“ (keine Leerzeichen)."
    return None


def pruefe_passwort(passwort: str, wiederholung: str | None = None) -> str | None:
    """Prüft ein neues Passwort (und optional die Wiederholung).

    Returns:
        None, wenn es in Ordnung ist – sonst eine verständliche Fehlermeldung.
    """
    if len(passwort) < PASSWORT_MIN:
        return f"Das Passwort muss mindestens {PASSWORT_MIN} Zeichen lang sein."
    if wiederholung is not None and passwort != wiederholung:
        return "Die beiden Passwörter stimmen nicht überein."
    return None


def hash_passwort(passwort: str, salz: str | None = None) -> tuple[str, str]:
    """Berechnet den Fingerabdruck (Hash) eines Passworts.

    Args:
        passwort: das Passwort im Klartext
        salz:     vorhandenes Salz (beim Anmelden) – oder None für ein neues (beim Registrieren)

    Returns:
        (salz, hash) – beides als Text aus Hexadezimalziffern
    """
    if salz is None:
        salz = secrets.token_hex(16)  # 16 zufällige Bytes
    fingerabdruck = hashlib.pbkdf2_hmac(
        "sha256", passwort.encode("utf-8"), bytes.fromhex(salz), WIEDERHOLUNGEN
    )
    return salz, fingerabdruck.hex()


def passwort_stimmt(passwort: str, salz: str, gespeicherter_hash: str) -> bool:
    """Vergleicht ein eingegebenes Passwort mit dem gespeicherten Fingerabdruck.

    compare_digest vergleicht so, dass man an der Rechenzeit nichts ablesen kann.
    """
    _, neu = hash_passwort(passwort, salz)
    return hmac.compare_digest(neu, gespeicherter_hash)

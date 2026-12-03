"""Zentrale Einstellungen (CQ-04: Einstellungen konfigurierbar machen).

Alle Werte können über Umgebungsvariablen überschrieben werden, z. B.:
    ARIGATO_SESSION_LENGTH=5 streamlit run app.py
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Ordner, in dem dieses Projekt liegt (eine Ebene über dem Paket "arigato").
PROJEKT_ORDNER = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    daten_ordner: Path  # Ordner mit allen Inhaltsdateien (Wörter, Zeichen, Pfad, Lexikon)
    fortschritt_pfad: Path  # alte Fortschrittsdatei (vor den Benutzerkonten) – nur zum Übernehmen
    konten_ordner: Path  # lokale Kontodateien (wenn keine Online-Datenbank eingerichtet ist)
    sitzungslaenge: int  # Wort-Aufgaben pro Lektion bzw. gemischter Wiederholung


def load_settings() -> Settings:
    """Liest die Einstellungen (mit sinnvollen Standardwerten)."""
    laenge_text = os.getenv("ARIGATO_SESSION_LENGTH", "10")
    try:
        laenge = max(1, int(laenge_text))
    except ValueError:
        laenge = 10  # Unsinnige Eingabe -> Standardwert statt Absturz
    return Settings(
        daten_ordner=Path(os.getenv("ARIGATO_DATA", PROJEKT_ORDNER / "data")),
        fortschritt_pfad=Path(
            os.getenv("ARIGATO_SAVE", PROJEKT_ORDNER / "speicher" / "fortschritt.json")
        ),
        konten_ordner=Path(os.getenv("ARIGATO_KONTEN", PROJEKT_ORDNER / "speicher" / "konten")),
        sitzungslaenge=laenge,
    )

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
    inhalte_pfad: Path
    fortschritt_pfad: Path
    sitzungslaenge: int


def load_settings() -> Settings:
    """Liest die Einstellungen (mit sinnvollen Standardwerten)."""
    laenge_text = os.getenv("ARIGATO_SESSION_LENGTH", "8")
    try:
        laenge = max(1, int(laenge_text))
    except ValueError:
        laenge = 8  # Unsinnige Eingabe -> Standardwert statt Absturz
    return Settings(
        inhalte_pfad=Path(os.getenv("ARIGATO_CONTENT", PROJEKT_ORDNER / "data" / "inhalte.json")),
        fortschritt_pfad=Path(
            os.getenv("ARIGATO_SAVE", PROJEKT_ORDNER / "speicher" / "fortschritt.json")
        ),
        sitzungslaenge=laenge,
    )

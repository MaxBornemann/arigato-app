"""Lernpfad: Welche Station ist freigeschaltet, welche geschafft?

Aufbau des Pfads (steht in data/pfad.json):
    Kapitel 1: Hiragana – erst die Grundzeichen Reihe für Reihe (mit Tests),
               dann Hiragana-Wörter
    Kapitel 2: Katakana – genauso
    Kapitel 3: Kanji – immer erst eine Kanji-Gruppe, dann Wörter damit
    Kapitel 4: Alltagssituationen – alle Schriften gemischt

Freischalt-Regel (bitte so im Bericht dokumentieren):
    - Die Stationen werden NACHEINANDER freigeschaltet: Eine Station ist
      offen, wenn alle Stationen davor geschafft sind. Die erste ist immer offen.
    - Eine Station ist GESCHAFFT, wenn …
        zeichen: alle Zeichen ihrer neuen Reihen „gelernt“ sind (mindestens Fach 2),
        test:    der Test einmal bestanden wurde (mindestens 80 %),
        woerter: alle Wörter mindestens die Hilfestufe FREISCHALT_STUFE
                 (= 2, „Auf Abruf“) erreicht haben.

Warum Stufe 2 und nicht 3 oder 4? Die höheren Stufen verlangen mehrere
richtige Antworten hintereinander. Für Anfänger*innen würde der Pfad dann sehr
lange blockieren. Bei Stufe 2 liest man die Wörter schon ohne feste Hilfe.

Wie bisher wird der Zustand jedes Mal aus dem Fortschritt BERECHNET und nie
extra gespeichert. So können Pfad und Fortschritt nie widersprüchlich sein.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

from dataclasses import dataclass

from arigato.content import STATION_TEST, STATION_WOERTER, STATION_ZEICHEN, Course, Station
from arigato.learning import WordProgress
from arigato.zeichen import ZeichenSatz, ist_sicher

FREISCHALT_STUFE = 2

# Aligatos Wachstumsstufen (Anteil geschaffter Stationen -> Stufe)
WACHSTUM_NAMEN = ("Ei", "Baby", "Kind", "Jugendlich", "Erwachsen", "Reisebereit")
WACHSTUM_GRENZEN = (0.0, 0.15, 0.35, 0.6, 1.0)  # ab diesem Anteil: Stufe 1, 2, 3, 4, 5


@dataclass(frozen=True)
class StationStatus:
    """Zustand einer Station (wird jedes Mal neu berechnet, nie gespeichert)."""

    station: Station
    freigeschaltet: bool
    abgeschlossen: bool
    erledigt: int  # z. B. sichere Zeichen oder Wörter ab Hilfestufe 2
    gesamt: int
    neu: int = 0  # noch nie geübte Wörter/Zeichen

    @property
    def anteil(self) -> float:
        """Fortschritt der Station zwischen 0.0 und 1.0."""
        return self.erledigt / self.gesamt if self.gesamt else 0.0


def reihen_bis(stationen: list[Station], station: Station) -> list[str]:
    """Alle Zeichen-Reihen desselben Satzes, die bis zu dieser Station dran waren.

    Bei einer Zeichen-Station sind ihre eigenen Reihen dabei, bei einem Test
    alle Reihen der Zeichen-Stationen davor. So werden alte Reihen weiter geübt.
    """
    reihen: list[str] = []
    for s in stationen:
        if s.typ == STATION_ZEICHEN and s.satz == station.satz:
            reihen.extend(r for r in s.reihen if r not in reihen)
        if s.id == station.id:
            break
    return reihen


# Eine Zeichen-Station ist geschafft, wenn mindestens 80 % ihrer neuen Zeichen
# „sicher“ sind (Fach 3). Wie beim Test: 80 % reichen, ein Ausrutscher ist erlaubt.
STATION_BESTEHEN_PROZENT = 80


def zeichen_noetig(gesamt: int) -> int:
    """Wie viele Zeichen einer Station sicher sein müssen (80 %, aufgerundet).

    Beispiel: 5 Zeichen -> 4, 10 Zeichen -> 8, 12 Zeichen -> 10.
    """
    return -(-gesamt * STATION_BESTEHEN_PROZENT // 100)  # ganzzahlig aufrunden


def station_statuses(
    course: Course,
    saetze: dict[str, ZeichenSatz],
    fortschritt: dict[str, WordProgress],
    zeichen_faecher: dict[str, int],
    bestandene_tests: set[str],
) -> list[StationStatus]:
    """Berechnet den Zustand aller Stationen in Pfad-Reihenfolge.

    Args:
        bestandene_tests: IDs der bestandenen Tests UND der schon einmal
            geschafften Zeichen-Stationen. Eine geschaffte Zeichen-Station bleibt
            so geschafft, auch wenn ein Zeichen später wieder ins Fach 1 rutscht –
            sonst wären plötzlich alle Stationen danach wieder gesperrt.
    """
    stationen = course.stationen
    # Ein bestandener Test prüft alle Zeichen davor. Die Zeichen-Stationen vor einem
    # bestandenen Test zählen deshalb als geschafft (wichtig für Konten von vor der
    # 80-%-Regel: Dort reichte noch Fach 2).
    durch_test_geschafft: set[str] = set()
    for i, s in enumerate(stationen):
        if s.typ == STATION_TEST and s.id in bestandene_tests:
            durch_test_geschafft.update(
                v.id for v in stationen[:i] if v.typ == STATION_ZEICHEN and v.satz == s.satz
            )
    ergebnis: list[StationStatus] = []
    bisher_alles_geschafft = True  # die erste Station ist immer offen
    for station in stationen:
        if station.typ == STATION_WOERTER:
            stufen = [fortschritt.get(wid, WordProgress()) for wid in station.woerter]
            erledigt = sum(1 for wp in stufen if wp.stufe >= FREISCHALT_STUFE)
            gesamt = len(stufen)
            neu = sum(1 for wp in stufen if wp.gesehen == 0)
            geschafft = erledigt == gesamt
        elif station.typ == STATION_ZEICHEN:
            zeichen = saetze[station.satz].zeichen_der_reihen(station.reihen)
            erledigt = sum(1 for z in zeichen if ist_sicher(zeichen_faecher, z.zeichen))
            gesamt = len(zeichen)
            neu = sum(1 for z in zeichen if z.zeichen not in zeichen_faecher)
            geschafft = (
                station.id in bestandene_tests
                or station.id in durch_test_geschafft
                or erledigt >= zeichen_noetig(gesamt)
            )
        else:  # STATION_TEST
            geschafft = station.id in bestandene_tests
            erledigt, gesamt, neu = int(geschafft), 1, 0
        ergebnis.append(
            StationStatus(
                station=station,
                freigeschaltet=bisher_alles_geschafft,
                abgeschlossen=geschafft,
                erledigt=erledigt,
                gesamt=gesamt,
                neu=neu,
            )
        )
        bisher_alles_geschafft = bisher_alles_geschafft and geschafft
    return ergebnis


def current_station(statuses: list[StationStatus]) -> StationStatus | None:
    """Die empfohlene nächste Station: die erste freie, noch nicht geschaffte.

    Gibt None zurück, wenn alles geschafft ist.
    """
    for status in statuses:
        if status.freigeschaltet and not status.abgeschlossen:
            return status
    return None


def unlocked_word_ids(statuses: list[StationStatus]) -> list[str]:
    """Alle Wort-IDs aus freigeschalteten Wort-Stationen (für Karteikarten, Memory, Mix)."""
    return [
        wid
        for s in statuses
        if s.freigeschaltet and s.station.typ == STATION_WOERTER
        for wid in s.station.woerter
    ]


def wachstum(statuses: list[StationStatus]) -> int:
    """Aligatos Wachstumsstufe 0–5 aus dem Anteil geschaffter Stationen.

    0 = Ei (noch keine Station geschafft) … 5 = Reisebereit (alles geschafft).
    """
    if not statuses:
        return 0
    geschafft = sum(1 for s in statuses if s.abgeschlossen)
    if geschafft == 0:
        return 0
    anteil = geschafft / len(statuses)
    stufe = 0
    for i, grenze in enumerate(WACHSTUM_GRENZEN, start=1):
        if anteil >= grenze:
            stufe = i
    return stufe


def stationen_bis_wachstum(statuses: list[StationStatus]) -> int | None:
    """Wie viele Stationen fehlen noch bis zur nächsten Wachstumsstufe? (None = ausgewachsen)"""
    stufe = wachstum(statuses)
    if stufe >= len(WACHSTUM_NAMEN) - 1:
        return None
    gesamt = len(statuses)
    geschafft = sum(1 for s in statuses if s.abgeschlossen)
    if stufe == 0:
        return 1
    grenze = WACHSTUM_GRENZEN[stufe]  # Grenze der NÄCHSTEN Stufe
    benoetigt = -(-grenze * gesamt // 1)  # aufrunden
    return max(1, int(benoetigt) - geschafft)

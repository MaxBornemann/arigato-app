"""Lernpfad: In welcher Reihenfolge werden Lektionen freigeschaltet?

Freischalt-Regel (bitte so im Bericht dokumentieren):
    - Lektion 1 ist immer offen.
    - Eine Lektion gilt als ABGESCHLOSSEN, wenn ALLE ihre Wörter mindestens
      die Hilfestufe FREISCHALT_STUFE (= 2, „Auf Abruf“) erreicht haben.
      Das heißt: Die Person liest jedes Wort ohne dauerhaft sichtbare
      Furigana oder Romaji.
    - Die nächste Lektion wird frei, sobald die vorherige abgeschlossen ist.

Warum Stufe 2 und nicht 3? Stufe 3 („Ohne Hilfe“) verlangt mehrere richtige
Antworten hintereinander. Für Anfänger*innen würde der Pfad dann sehr lange
blockieren. Bei Stufe 2 liest man die Wörter schon ohne feste Hilfe, kann
aber bei Bedarf noch nachsehen. Die Zahl ist in einer Konstante änderbar.

Das Modul benutzt kein Streamlit und ist daher direkt testbar.
"""

from __future__ import annotations

from dataclasses import dataclass

from arigato.content import Lesson
from arigato.learning import WordProgress

FREISCHALT_STUFE = 2


@dataclass(frozen=True)
class LessonStatus:
    """Zustand einer Lektion im Pfad (wird jedes Mal neu berechnet, nie gespeichert)."""

    lesson: Lesson
    freigeschaltet: bool
    abgeschlossen: bool
    sicher: int  # Anzahl Wörter mit Stufe >= FREISCHALT_STUFE
    gesamt: int

    @property
    def anteil(self) -> float:
        """Fortschritt der Lektion zwischen 0.0 und 1.0."""
        return self.sicher / self.gesamt if self.gesamt else 0.0


def lesson_statuses(
    lessons: tuple[Lesson, ...] | list[Lesson], progress: dict[str, WordProgress]
) -> list[LessonStatus]:
    """Berechnet den Zustand aller Lektionen in Pfad-Reihenfolge.

    Der Zustand wird aus dem gespeicherten Wort-Fortschritt ABGELEITET.
    Wir speichern also nicht extra „Lektion 2 ist frei“, sondern rechnen
    es jedes Mal aus. So können Pfad und Fortschritt nie widersprüchlich sein.
    """
    ergebnis: list[LessonStatus] = []
    vorherige_fertig = True  # Lektion 1 ist immer offen
    for lesson in lessons:
        sicher = sum(
            1
            for wid in lesson.woerter
            if progress.get(wid, WordProgress()).stufe >= FREISCHALT_STUFE
        )
        abgeschlossen = sicher == len(lesson.woerter)
        ergebnis.append(
            LessonStatus(
                lesson=lesson,
                freigeschaltet=vorherige_fertig,
                abgeschlossen=abgeschlossen,
                sicher=sicher,
                gesamt=len(lesson.woerter),
            )
        )
        vorherige_fertig = vorherige_fertig and abgeschlossen
    return ergebnis


def current_lesson(statuses: list[LessonStatus]) -> LessonStatus | None:
    """Die empfohlene nächste Lektion: die erste freie, noch nicht abgeschlossene.

    Gibt None zurück, wenn alles abgeschlossen ist.
    """
    for status in statuses:
        if status.freigeschaltet and not status.abgeschlossen:
            return status
    return None


def unlocked_word_ids(statuses: list[LessonStatus]) -> list[str]:
    """Alle Wort-IDs aus freigeschalteten Lektionen (für Karteikarten und Mix)."""
    return [wid for s in statuses if s.freigeschaltet for wid in s.lesson.woerter]

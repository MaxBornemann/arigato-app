# Verbesserungen nach dem ersten Test (19.11.2026)

Diese Datei erklärt die vier Änderungen nach unserem ersten Test des Prototyps.
Jeder Abschnitt folgt demselben Muster: **Beobachtung → Lösung → Regel → wo im Code → Test → Grenzen.**
So können wir sie direkt für die Dokumentation des Entwicklungsprozesses nutzen.

---

## 1. Schummelschutz: Wortliste während der Übung ausblenden

**Beobachtung.** In der Seitenleiste standen alle Wörter mit ihrer Bedeutung, also
etwa „水 · Wasser“. Wer dort nachsah, wurde von der App trotzdem mit „richtig ohne
Lesehilfe“ bewertet und stieg eine Hilfestufe auf. Die Hilfestufen zeigten damit nicht
mehr, was jemand wirklich lesen kann.

**Lösung.** Während einer Übung zeigt die Seitenleiste nur noch „Übung läuft“ und den
Knopf „Übung abbrechen“. Die Wortliste erscheint erst wieder im Lernpfad und auf der
Auswertungsseite. Wörter aus noch gesperrten Lektionen zeigen statt der Bedeutung ein „?“.

**Wo im Code.** `app.py`, Abschnitt 3 „Seitenleiste“: die Abfrage `if state.seite == "uebung"`.

**Grenzen.** Ganz verhindern lässt sich Schummeln nicht, man kann etwa ein Wörterbuch
oder die Karteikarten in einem zweiten Tab öffnen. Wir entfernen nur die
offensichtliche Abkürzung in der App selbst.

**Nebenbei behoben.** Bei einer neuen Sitzung konnte die Antwortauswahl der vorigen
Sitzung „hängen bleiben“, weil der Widget-Key nur die Aufgabennummer enthielt. Jetzt
enthält der Key auch die Sitzungsnummer (`state.sitzung_nr`).

---

## 2. Eselsbrücken und Zeichen-Zerlegung

**Beobachtung.** Für Anfänger*innen sind die Schriftzeichen zunächst nur Formen. Eine
Merkhilfe gab es bisher nur nach einer falschen Antwort.

**Lösung.** Zwei Ergänzungen:

1. **Knopf „💡 Eselsbrücke“** während der Aufgabe. Ari zeigt dann die Merkhilfe des Wortes.
2. **Zeichen-Zerlegung** nach jeder Antwort und auf der Rückseite der Karteikarten. Jedes
   Wort wird in Bausteine zerlegt: bei Kanji mit Bedeutung (先 = vorher, 生 = geboren),
   bei Kana mit Umschrift (コ = ko, ー = Vokal lang …).

**Regel.** Eine Eselsbrücke zählt genauso als Hilfe wie die Lesehilfe. Sie verrät oft
schon die Bedeutung, etwa „koo-hii ≈ coffee“.

| Antwort | Folge für die Hilfestufe |
|---|---|
| richtig, keine Hilfe genutzt | +1 |
| richtig, Lesehilfe **oder** Eselsbrücke genutzt | bleibt |
| falsch / „Weiß ich nicht“ | −1 und Wiederholung |

**Wo im Code.**
- Daten: Feld `zeichen` in `data/inhalte.json`, geprüft in `content.py` (`_parse_zeichen`)
- Anzeige: `render.py` (`characters_html`)
- Zählen als Hilfe: `app.py`, `handle_answer` (`hilfe_genutzt = bool(state.hilfen)`)

**Test.** `test_jedes_wort_hat_zeichen_zerlegung`, `test_stufe_steigt_nur_ohne_hilfe`

**Grenzen.** Die Eselsbrücken sind **ungeprüfte Entwürfe**. Manche sind bewusst
Merksätze und keine korrekte Herkunft der Zeichen. Die Bedeutungen der einzelnen Kanji
sind vereinfacht. Beides muss eine Person mit Japanischkenntnissen prüfen.

---

## 3. Lernpfad mit Lektionen

**Beobachtung.** Alle 12 Wörter kamen gemischt dran. Für echte Anfänger*innen ist das
viel auf einmal, und man sieht nicht, wo man im Lernprozess steht.

**Lösung.** Die Wörter sind auf 4 Lektionen aufgeteilt, die nacheinander freigeschaltet werden:

| Lektion | Wörter | Gedanke dahinter |
|---|---|---|
| 1 🌱 Erste Wörter | ありがとう, 水, 猫 | Einstieg: Hiragana und drei einfache Kanji |
| 2 ☕ Katakana im Café | コーヒー, パン, テレビ | eine neue Schrift: Fremdwörter in Katakana |
| 3 🏫 In der Schule | 本, 学校, 先生 | zusammengesetzte Kanji-Wörter |
| 4 🚃 Unterwegs | 駅, 電車, 日本 | weitere Kanji-Komposita |

Die Startseite zeigt den Pfad mit Knoten: ✓ = abgeschlossen, rot = aktuelle Lektion,
🔒 = gesperrt. Zusätzlich gibt es eine **gemischte Wiederholung** über alle
freigeschalteten Wörter.

**Freischalt-Regel.**
- Lektion 1 ist immer offen.
- Eine Lektion ist **abgeschlossen**, wenn **alle** ihre Wörter mindestens Hilfestufe 2
  („Auf Abruf“) erreicht haben. Die Person liest sie dann ohne dauerhaft sichtbare
  Furigana oder Romaji.
- Die nächste Lektion öffnet sich, wenn die vorherige abgeschlossen ist.

*Warum Stufe 2 und nicht 3?* Für Stufe 3 braucht man pro Wort drei richtige Antworten
ohne Hilfe. Der Pfad würde dann für Anfänger*innen sehr lange blockieren. Der Wert
steht in der Konstante `FREISCHALT_STUFE` und kann nach Tests mit Lernenden angepasst
werden. Diese Entscheidung sollten wir in der Präsentation begründen.

**Sitzungslänge.** In einer Lektion gibt es höchstens 2 Aufgaben pro Wort, also 6.
Die gemischte Wiederholung hat 8 Aufgaben. Die falschen Antwortoptionen kommen aus
allen 12 Wörtern, sonst gäbe es bei 3 Wörtern keine 4 Optionen.

**Designentscheidung.** Wir speichern nicht „Lektion 2 ist frei“. Der Pfad wird jedes
Mal aus dem Wort-Fortschritt **berechnet**. So können Pfad und Fortschritt nie
widersprüchlich sein (CQ-04).

**Wo im Code.**
- Lektionen: `"lektionen"` in `data/inhalte.json`, geprüft in `content.py` (`_parse_lessons`)
- Regel: `arigato/path.py` (`lesson_statuses`, `current_lesson`)
- Anzeige: `app.py`, `page_path`

**Tests.** `tests/test_path_flashcards.py`: Am Anfang ist nur Lektion 1 frei; die
Freischaltung bei Stufe 2; ein unsicheres Wort blockiert; die Reihenfolge wird erzwungen;
4 Optionen auch in einer Lektion mit 3 Wörtern.

---

## 4. Karteikarten (Lernkartei)

**Beobachtung.** Manchmal will man einfach schnell Vokabeln wiederholen, ohne Satz und
ohne Auswahlaufgabe.

**Lösung.** Ein eigener Karteikarten-Modus (Knopf „🃏 Karteikarten“):
- **Vorderseite:** das Wort ohne Lesehilfe (oder umgekehrt die deutsche Bedeutung)
- **Rückseite:** Furigana, Romaji, Bedeutung, Zeichen-Zerlegung, Eselsbrücke
- Die Person bewertet sich selbst mit „😊 Gewusst“ oder „😕 Nicht gewusst“
- Wählbar sind der Stapel (alle freigeschalteten Wörter oder eine Lektion) und die Richtung

**Regel (Lernkartei nach Leitner, 3 Fächer).**
- Neue Karten liegen in Fach 1.
- „Gewusst“: die Karte rückt ein Fach weiter (höchstens Fach 3).
- „Nicht gewusst“: die Karte fällt zurück in Fach 1.
- Als nächste Karte kommt eine aus dem **niedrigsten belegten Fach**, darin zufällig,
  aber nie dieselbe Karte zweimal direkt hintereinander.

**Wichtige Designentscheidung.** Karteikarten wirken **nicht** auf die Hilfestufen und
den Lernpfad. Bei Karteikarten bewertet sich die Person selbst, und die App kann das
nicht prüfen. Laut Aufgabenstellung (GF-03, Abschnitt 2.2) dürfen wir nur Bewertungen
zusagen, die wir auch belegen können. Deshalb werden beide Fortschritte getrennt
gespeichert: `fortschritt` (geprüft) und `karteikarten` (Selbstbewertung).

**Wo im Code.**
- Regel: `arigato/flashcards.py` (`rate_card`, `next_card`, `box_counts`)
- Speichern: `storage.py`, Feld `karteikarten`. Alte Speicherdateien ohne dieses Feld
  lassen sich weiter laden.
- Anzeige: `app.py`, `page_flashcards`; Karte: `render.py`, `flashcard_html`

**Tests.** Gewusst/nicht gewusst; das niedrigste Fach kommt zuerst; keine direkte
Wiederholung; leerer Stapel; Speichern und Laden der Fächer; alte Speicherdatei.

**Grenzen.** Selbstbewertung ist ehrlich gemeint, aber nicht überprüfbar. Bei 12 Wörtern
und 3 Fächern ist die Kartei klein. Der Nutzen einer Lernkartei zeigt sich erst bei
mehr Wörtern und über mehrere Tage. Einen Lerneffekt haben wir damit **nicht**
nachgewiesen.

---

## Übersicht: neue und geänderte Dateien

| Datei | Änderung |
|---|---|
| `arigato/path.py` | **neu**: Lernpfad-Regel |
| `arigato/flashcards.py` | **neu**: Karteikarten-Regel |
| `tests/test_path_flashcards.py` | **neu**: 11 Tests |
| `data/inhalte.json` | Felder `zeichen` und `lektionen`; Eselsbrücke für 猫 verbessert |
| `arigato/content.py` | `Lesson`, `Course`, `load_course`, Prüfung von Zeichen und Lektionen |
| `arigato/learning.py` | Eselsbrücke zählt als Hilfe; Antwortoptionen aus allen Wörtern |
| `arigato/storage.py` | speichert Karteikarten-Fächer (Dateiversion 2) |
| `arigato/render.py` | Zeichen-Kacheln, Karteikarte, Pfad-Knoten |
| `app.py` | Lernpfad als Startseite, Schummelschutz, Eselsbrücke-Knopf, Karteikarten-Seite |

Stand: 33 automatische Tests, alle bestanden.

# Arigato 🐊 – Japanisch lesen mit Ari

Prototyp der Gruppe 2 (Japanisch: Schriftformen und Lesehilfen verknüpfen).
Echte Anfänger*innen lesen Alltagswörter in kurzen Sätzen. Die Lesehilfen
(Furigana und Romaji) werden pro Wort nach und nach ausgeblendet. Ein Lernpfad
mit 4 Lektionen gibt die Reihenfolge vor, Karteikarten helfen beim schnellen
Wiederholen.

Was sich nach dem ersten Test geändert hat und warum: siehe
[`docs/verbesserungen.md`](docs/verbesserungen.md).

## Starten

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Die App öffnet sich im Browser unter http://localhost:8501.

Tests und Codeprüfung (CQ-01, CQ-02):

```bash
pytest            # 33 Tests: Lernregeln, Lernpfad, Karteikarten, Inhalte, Speicherung
ruff format .     # Code einheitlich formatieren
ruff check .      # Stil- und Fehlerprüfung
```

## Aufbau (CQ-02)

| Datei | Aufgabe | Benutzt Streamlit? |
|---|---|---|
| `app.py` | Oberfläche: Seiten, Knöpfe, Anzeige | ja |
| `arigato/learning.py` | Lernregeln: Hilfestufen, Auswertung, Feedback, Wiederholung | nein |
| `arigato/path.py` | Lernpfad: welche Lektion ist freigeschaltet? | nein |
| `arigato/flashcards.py` | Karteikarten: Lernkartei mit 3 Fächern | nein |
| `arigato/content.py` | Wörter und Lektionen aus `data/inhalte.json` laden und prüfen | nein |
| `arigato/storage.py` | Fortschritt in `speicher/fortschritt.json` speichern und laden | nein |
| `arigato/render.py` | HTML für Furigana (`<ruby>`), Zeichen-Kacheln, Karteikarten, Pfad und Ari (SVG) | nein |
| `arigato/styles.py` | CSS-Gestaltung | nein |
| `arigato/config.py` | Einstellungen (über Umgebungsvariablen änderbar) | nein |
| `tests/` | automatische Tests ohne Oberfläche | nein |

Weg einer Eingabe (CQ-03): Klick auf „Prüfen“ in `app.py` → `classify_answer()` →
`build_feedback()` → `apply_answer()` (Hilfestufe und Wiederholung) → `save_progress()`.

## Lernregeln (für den Bericht)

**Hilfestufen je Wort**

| Stufe | Sichtbar |
|---|---|
| 0 Volle Hilfe | Furigana + Romaji |
| 1 Furigana | nur Furigana |
| 2 Auf Abruf | nichts, Knopf „Lesehilfe zeigen“ |
| 3 Ohne Hilfe | keine Lesehilfe |

- Richtig ohne Hilfe → +1 Stufe
- Richtig mit abgerufener Lesehilfe **oder** Eselsbrücke → Stufe bleibt
- Falsch oder „Weiß ich nicht“ → −1 Stufe, und das Wort kommt nach 2 anderen Aufgaben noch einmal (GF-05)
- Die nächste Aufgabe ist eine fällige Wiederholung, sonst ein noch nicht gezeigtes Wort mit der niedrigsten Stufe. Dasselbe Wort kommt nie zweimal direkt hintereinander.
- **Lernpfad:** Eine Lektion ist abgeschlossen, wenn alle ihre Wörter mindestens Stufe 2 haben; dann öffnet sich die nächste.
- **Karteikarten:** „Gewusst“ → ein Fach weiter (max. 3), „Nicht gewusst“ → Fach 1; das niedrigste Fach kommt zuerst. Selbstbewertung, daher ohne Einfluss auf die Hilfestufen.
- **Schummelschutz:** Während der Übung zeigt die Seitenleiste keine Bedeutungen.
- Leere Eingabe → Hinweis, es wird nichts gezählt (GF-03). Multiple Choice hat keine unsicheren Fälle: Jede Antwort ist eindeutig richtig oder falsch.

## Einstellungen

| Variable | Standard | Bedeutung |
|---|---|---|
| `ARIGATO_SESSION_LENGTH` | 8 | Aufgaben pro Sitzung |
| `ARIGATO_CONTENT` | `data/inhalte.json` | Inhaltsdatei |
| `ARIGATO_SAVE` | `speicher/fortschritt.json` | Fortschrittsdatei |

## Inhalte und Prüfstatus

12 Wörter in 4 Lektionen: 8 in Kanji, 1 in Hiragana, 3 in Katakana, jeweils mit
Zeichen-Zerlegung und Eselsbrücke. **Alle Inhalte sind ungeprüfte Entwürfe.** Vor der Abgabe muss eine Person mit sicheren Japanischkenntnissen sie prüfen
und im Feld `geprueft_von` eintragen (Abschnitt 2.3 der Aufgabenstellung). Das gilt
besonders für die Merkhilfen: Einige sind Eselsbrücken und keine wissenschaftlichen
Herleitungen der Zeichen.

Maskottchen Ari ist im Code selbst als SVG gezeichnet (`arigato/render.py`). Es werden keine fremden Bilder verwendet.

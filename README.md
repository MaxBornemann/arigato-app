# Arigato 🐊 – Japanisch lesen mit Aligato

Prototyp der Gruppe 2 (Japanisch: Schriftformen und Lesehilfen verknüpfen).
Ziel: Japan-Reisende sollen japanische Schrift **lesen und verstehen** – Schilder,
Speisekarten, Fahrpläne und Alltagstexte. Aktives Sprechen ist bewusst kein Lernziel;
Audio dient nur dem Hörverständnis.

Der Lernpfad beginnt mit den **Hiragana-Grundzeichen**, dann folgen Hiragana-Wörter,
Katakana, Kanji und zum Schluss **Alltagssituationen**. Maskottchen **Aligato** wächst
mit dem Fortschritt vom Ei bis „reisebereit“ – und wird krank, wenn man den Lernstreak
abreißen lässt.

Was sich nach den Tests geändert hat und warum: siehe
[`docs/verbesserungen.md`](docs/verbesserungen.md).

## Online-Version

Die App kann über einen Link im Internet laufen (Streamlit Community Cloud + Online-Datenbank
Supabase für Konten und Fortschritt). Schritt-für-Schritt-Anleitung:
[`docs/ONLINE_STELLEN.md`](docs/ONLINE_STELLEN.md).

## Starten

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt   # App + Test-Werkzeuge
streamlit run app.py
```

Die App öffnet sich im Browser unter http://localhost:8501.

Statt `streamlit run app.py` geht auch `python app.py` bzw. in PyCharm der grüne Pfeil ▶:
`app.py` erkennt, dass kein Streamlit-Server läuft, und startet ihn selbst. (Früher kam
dabei die Warnung „missing ScriptRunContext“.)

Tests und Codeprüfung (CQ-01, CQ-02):

```bash
pytest            # 120 Tests: Lernregeln, Inhalte, Pfad, Zeichen, Blöcke, Dialoge, Lexikon, Konten, Speicherung
ruff format .     # Code einheitlich formatieren
ruff check .      # Stil- und Fehlerprüfung
```

## Aufbau (CQ-02)

| Datei | Aufgabe | Streamlit? |
|---|---|---|
| `app.py` | Einstieg: Inhalte laden, Zustand anlegen, Seite wählen | ja |
| `seiten/*.py` | eine Datei pro Seite (Anmeldung, Lernpfad, Lektion, Zeichen, Karteikarten, Memory, Wortschatz, Lexikon, Statistik, Seitenleiste) | ja |
| `arigato/learning.py` | Hilfestufen, Auswertung, Feedback, Wiederholung | nein |
| `arigato/lektion.py` | Ablauf einer Lektion: abwechselnde Aufgaben, Memory, Dialog | nein |
| `arigato/zeichen.py` | Hiragana, Katakana, Kanji lernen; automatische Reihen; Tests | nein |
| `arigato/bloecke.py` | Zeichenblöcke und automatische Zeichen-Zerlegung | nein |
| `arigato/eingabe.py` | eigene Eingaben prüfen (Bedeutung, Lesung, Tippfehler) | nein |
| `arigato/path.py` | Lernpfad (Stationen) und Aligatos Wachstum | nein |
| `arigato/statistik.py` | Statistik, Lernstreak, Aligatos Laune | nein |
| `arigato/lexikon.py` | Fragenfeld: Suche in den Theorie-Texten | nein |
| `arigato/konten.py` | Regeln für Benutzername/Passwort, Passwort-Hash (PBKDF2) | nein |
| `arigato/speicherort.py` | Konten speichern: lokal (Datei je Konto) oder online (Supabase) | nein |
| `arigato/memory.py` | Memory-Spiel | nein |
| `arigato/flashcards.py` | Lernkartei mit 3 Fächern | nein |
| `arigato/content.py` | Inhalte laden, Kurzschreibweise für Sätze lesen, alles prüfen | nein |
| `arigato/storage.py` | Fortschritt speichern und laden (auch alte Dateien) | nein |
| `arigato/render.py` | HTML: Furigana, Karten, Dialoge, Tabellen, Audio-Knopf, Aligato (SVG) | nein |
| `arigato/styles.py`, `arigato/config.py` | Gestaltung, Einstellungen | nein |
| `tests/` | automatische Tests ohne Oberfläche | nein |

Weg einer Eingabe (CQ-03): Klick auf „Prüfen“ in `seiten/lektion.py` → `classify_answer()` /
`classify_input()` / `classify_blocks()` → `build_feedback()` → `apply_answer()` (Hilfestufe,
Wiederholung) → `save_progress()`.

Tabellen und Diagramme sind eigenes HTML (`table_html`, `bars_html`) statt `st.dataframe`/
`st.bar_chart`, weil Windows „Smart App Control“ das dafür nötige Paket pandas blockieren kann.

## Inhalte (`data/`)

| Datei | Inhalt |
|---|---|
| `woerter_hiragana.json` | 55 Alltagswörter und Satzbausteine, Sätze komplett in Hiragana |
| `woerter_katakana.json` | 54 Fremdwörter (Reise, Restaurant, Shopping, Technik) |
| `woerter_kanji.json` | 94 Wörter: Zahlen, Geld, Zeit, Richtungen, Verkehr, Essen, Menschen, Notfall |
| `woerter_situationen.json` | 49 Redewendungen für 8 Urlaubssituationen |
| `zeichen_hiragana.json`, `zeichen_katakana.json` | je 46 Grundzeichen + 25 mit ゛/゜, mit Merkhilfen |
| `zeichen_kanji.json` | 103 Kanji in 9 Themengruppen mit Bedeutung, Lesungen, Merkhilfe |
| `pfad.json` | Lernpfad: 4 Kapitel, 70 Stationen, Dialoge, Themenliste |
| `lexikon.json` | 29 Theorie-Einträge für das Fragenfeld |

Jeder Worteintrag hat: japanische Schreibweise, Lesung, Romaji, deutsche Übersetzung (plus
Alternativen), Beispielsatz mit Übersetzung, Schwierigkeit 1–3 und Themen. Die **Schrift**
(Hiragana, Katakana, Kanji oder Kombination) erkennt die App selbst, die **Zeichen-Zerlegung**
erzeugt sie aus den Zeichentabellen, und das **Audio** liest die Lesung über die Sprachausgabe
des Browsers vor (keine Audiodateien nötig). Dafür braucht das Gerät eine **japanische
Stimme**: Chrome und Edge bringen eine mit, Firefox und manche Handys nutzen nur die Stimmen
des Betriebssystems – fehlt dort Japanisch, zeigt die App einen Hinweis.

**Kurzschreibweise für Sätze:** `<…>` markiert das Zielwort, `{漢字|よみ}` die Furigana,
`[[wort-id]]` (nur in Dialogen) eine Lücke. Beispiel: `<{水|みず}>をください。`

**Alle Inhalte sind ungeprüfte Entwürfe.** Vor der Abgabe muss eine Person mit sicheren
Japanischkenntnissen sie prüfen und im Feld `geprueft_von` eintragen. Das gilt besonders für
Merkhilfen und Dialoge.

## Lernregeln (für den Bericht)

**Lernpfad:** Stationen werden nacheinander freigeschaltet. Zeichen-Station geschafft =
mindestens 80 % der neuen Zeichen „sicher“ (Fach 3, z. B. 4 von 5) – danach bleibt sie
geschafft, auch wenn ein Zeichen später zurückfällt; Test geschafft = 8 von 10 richtig; Wort-Lektion geschafft =
alle Wörter mindestens Hilfestufe 2.

**Hilfestufen je Wort**

| Stufe | Sichtbar | Aufgabe |
|---|---|---|
| 0 Volle Hilfe | Furigana + Romaji | Multiple Choice |
| 1 Furigana | nur Furigana (bei Kana-Wörtern: Romaji über dem Wort) | Multiple Choice |
| 2 Auf Abruf | nichts, Knopf „Lesehilfe zeigen“ | Multiple Choice |
| 3 Ohne Hilfe | keine Lesehilfe | Multiple Choice |
| 4 Selbst eingeben | keine Lesehilfe, keine Vorschläge | Bedeutung tippen |

- Richtig ohne Hilfe → +1 Stufe · mit Lesehilfe oder Eselsbrücke → bleibt · falsch → −1 Stufe
  und Wiederholung nach 2 anderen Aufgaben (GF-05).
- **Abwechselnde Aufgaben:** Lesen, Lesen, Hören, Lesen, Zeichenblöcke … In der Mitte eine
  Memory-Runde, am Ende ein Dialog mit Lücken. Memory und Dialog ändern keine Hilfestufen.
- **Zeichen lernen:** Fächer 1–3; neue Zeichen werden vorgestellt; max. 3 gleichzeitig neu;
  Reihen kommen automatisch dazu, alte Reihen werden weiter abgefragt.
- **Eingabe prüfen:** Groß-/Kleinschreibung, Artikel, Satzzeichen, ä/ae egal; Klammertext
  freiwillig; ab 6 Buchstaben ein Tippfehler erlaubt; Romaji-Varianten (shi/si, ō/ou) gleich.
- **Karteikarten:** Japanisch → Deutsch: tippen; Deutsch → Japanisch: Zeichenblöcke; oder
  Selbstbewertung. Fächer getrennt von den Hilfestufen.
- **Neue Wörter/Zeichen:** goldener Rahmen und „✨ NEU“.
- **Lernstreak & Aligato:** Lerntag = mindestens eine Antwort. Aligato ist froh (heute
  gelernt), wartet (gestern zuletzt), ist krank (2–3 Tage nichts) oder beleidigt abgereist
  (ab 4 Tagen) – und sofort wieder da, wenn man lernt. Er wächst mit dem Anteil geschaffter
  Stationen: Ei, Baby, Kind, Jugendlich, Erwachsen, Reisebereit.
- **Fragenfeld:** Offline-Suche in Titeln (5 Punkte), Stichwörtern (3) und Texten (1).
- **Schummelschutz:** Während Übung und Test ist das Menü ausgeblendet.
- **Station geschafft:** Sind die Anforderungen einer Station erfüllt, fragt die App, ob man wiederholen, zurück zum Lernpfad oder zur nächsten Station möchte.
- **Benutzerkonten:** Benutzername 3–20 Zeichen, Passwort ab 6 Zeichen. Gespeichert wird nur ein Hash mit Salz (PBKDF2, 200.000 Runden) – nie das Passwort. Beim Anmelden gibt es für „Name unbekannt“ und „Passwort falsch“ dieselbe Meldung; jede Fehleingabe verzögert etwas.
- **Darkmode:** Zwei Farbsätze (hell/dunkel) in `styles.py`; ein kleines Skript schaltet beim Wechsel des Farbschemas sofort um.

## Einstellungen

| Variable | Standard | Bedeutung |
|---|---|---|
| `ARIGATO_SESSION_LENGTH` | 10 | Wort-Aufgaben pro Lektion |
| `ARIGATO_DATA` | `data/` | Ordner mit allen Inhaltsdateien |
| `ARIGATO_KONTEN` | `speicher/konten/` | lokale Kontodateien (wenn keine Online-Datenbank) |
| `ARIGATO_SAVE` | `speicher/fortschritt.json` | alte Fortschrittsdatei (kann ins erste Konto übernommen werden) |

Maskottchen Aligato ist im Code selbst als SVG gezeichnet (`arigato/render.py`). Es werden keine fremden Bilder verwendet.

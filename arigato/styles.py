"""Gestaltung der App (CSS) – für helles UND dunkles Farbschema.

Farbidee: warmes Papier-Weiß wie Washi-Papier, Rot wie die japanische Flagge
(für Hervorhebungen) und Grün für Aligato.

So funktioniert der Darkmode:
    Alle Farben stehen als CSS-Variablen (z. B. --karte, --tinte) in einem
    Farbsatz. Es gibt zwei Farbsätze: HELL und DUNKEL. Die Funktion css()
    setzt den passenden Farbsatz ein. Welcher passt, fragt app.py bei
    Streamlit ab (st.context.theme.type ist "light" oder "dark").
    Die Regeln weiter unten benutzen NUR die Variablen – deshalb sehen alle
    Karten, Blasen und Tabellen in beiden Farbschemata stimmig aus.
"""

from __future__ import annotations

HELL = {
    "rot": "#D7263D",
    "rot-dunkel": "#B81E33",
    "gruen": "#4E9A4E",
    "gruen-hell": "#E6F4DA",
    "gruen-rand": "#BFE3A8",
    "papier": "#FBF7F0",
    "karte": "#FFFFFF",
    "karte2": "#FFFCF6",
    "rand": "#F1E8DA",
    "rand-stark": "#E8DCCB",
    "tinte": "#2B2B2B",
    "grau": "#8A8378",
    "gold": "#F2B705",
    "gold-hell": "#FFF3C4",
    "gold-text": "#7A4B00",
    "gelb-hell": "#FFFBEF",
    "gelb-rand": "#F5DFA8",
    "rot-hell": "#FFE3E6",
    "rot-rand": "#F6C1C8",
    "blau-hell": "#F3F9FD",
    "blau-rand": "#B9D4E6",
    "markierung": "#FFD6DB",
    "schatten": "rgba(80, 60, 30, .08)",
    "gesperrt": "#E9E2D6",
    "gesperrt-text": "#9C9384",
    "tabelle-kopf": "#F3EBDD",
    "leer": "#D9CDBB",
    "s-hira": "#2F6B2F",
    "s-kata": "#2E6FB7",
}

DUNKEL = {
    "rot": "#E8445A",
    "rot-dunkel": "#C9283F",
    "gruen": "#6CBF6C",
    "gruen-hell": "#23331F",
    "gruen-rand": "#3F6B3A",
    "papier": "#1B1A18",
    "karte": "#26241F",
    "karte2": "#2D2A24",
    "rand": "#3A362F",
    "rand-stark": "#4A453C",
    "tinte": "#EDE7DC",
    "grau": "#A79F92",
    "gold": "#F2B705",
    "gold-hell": "#3A3220",
    "gold-text": "#FFD98A",
    "gelb-hell": "#2E2A1E",
    "gelb-rand": "#6B5A2A",
    "rot-hell": "#3A2226",
    "rot-rand": "#7A3A44",
    "blau-hell": "#1E2A33",
    "blau-rand": "#3D5A70",
    "markierung": "#5A2A33",
    "schatten": "rgba(0, 0, 0, .35)",
    "gesperrt": "#34312B",
    "gesperrt-text": "#8C857A",
    "tabelle-kopf": "#322F29",
    "leer": "#5A544A",
    "s-hira": "#7BC47B",
    "s-kata": "#6FA8E8",
}

_REGELN = """
@import url('https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;700;800&family=Noto+Sans+JP:wght@400;700&display=swap');

.stApp { background: var(--papier); }
html, body, [class*="css"], .stMarkdown, .stButton button, .stRadio label {
  font-family: 'M PLUS Rounded 1c', 'Noto Sans JP', sans-serif;
}
/* Genug Abstand nach oben: Die Streamlit-Kopfleiste ist ca. 3,75rem hoch
   und würde sonst Fortschrittsbalken und Überschriften verdecken. */
.block-container, [data-testid="stMainBlockContainer"] {
  max-width: 820px; padding-top: 5rem;
}
[data-testid="stSidebarContent"] { padding-top: .5rem; }

/* Kopfbereich der Startseite */
.hero {
  display: flex; align-items: center; gap: 1.5rem; flex-wrap: wrap;
  background: var(--karte); border-radius: 28px; padding: 1.5rem 2rem;
  box-shadow: 0 8px 30px var(--schatten); border: 2px solid var(--rand); margin-bottom: 1.2rem;
}
.hero h1 { font-size: 2.4rem; font-weight: 800; margin: 0; padding: 0; color: var(--tinte); }
.hero h1 span { color: var(--rot); }
.hero p { margin: .3rem 0 0; color: var(--grau); font-size: 1.05rem; }

/* Die Aufgabe */
.aufgabe {
  background: var(--karte); border-radius: 28px; padding: 2rem 1.5rem 1.4rem;
  text-align: center; border: 2px solid var(--rand);
  box-shadow: 0 8px 30px var(--schatten); margin: .6rem 0 1rem; color: var(--tinte);
}
.satz {
  font-family: 'Noto Sans JP', sans-serif; font-size: 2.6rem;
  line-height: 2.2; color: var(--tinte); letter-spacing: .05em;
}
.satz rt { font-size: .38em; color: var(--rot); letter-spacing: 0; }
.satz rt.rt-romaji { font-family: 'M PLUS Rounded 1c', sans-serif; font-style: italic; }
.ziel {
  background: linear-gradient(transparent 62%, var(--markierung) 62%);
  border-bottom: 4px solid var(--rot); padding: 0 .1em; font-weight: 700;
}
.romaji { color: var(--grau); font-size: 1.15rem; font-style: italic; margin-top: .2rem; }
.deutsch { color: var(--gruen); font-size: 1.05rem; margin-top: .4rem; font-weight: 700; }
.frage { font-size: 1.15rem; font-weight: 700; margin-top: 1rem; color: var(--tinte); }

.badges { display: flex; gap: .4rem; justify-content: center; margin-bottom: .6rem;
  flex-wrap: wrap; }
.badge {
  font-size: .78rem; padding: .2rem .7rem; border-radius: 999px;
  background: var(--gruen-hell); color: var(--gruen); font-weight: 700;
}
.badge.rot { background: var(--rot-hell); color: var(--rot); }
.badge.neu { background: linear-gradient(90deg, #FFE08A, #FFC94D); color: #7A4B00; }

/* Aligato mit Sprechblase */
.ari-zeile { display: flex; align-items: center; gap: 1rem; margin: .6rem 0; }
.aligato { flex-shrink: 0; filter: drop-shadow(0 6px 10px rgba(0,0,0,.08)); }
.blase {
  position: relative; background: var(--karte); border-radius: 22px; padding: 1rem 1.2rem;
  border: 2px solid var(--rand); flex: 1; color: var(--tinte);
}
.blase::before {
  content: ""; position: absolute; left: -12px; top: 40%;
  border: 10px solid transparent; border-right-color: var(--rand);
}
.blase-froh { border-color: var(--gruen-rand); background: var(--gruen-hell); }
.blase-traurig { border-color: var(--rot-rand); background: var(--rot-hell); }
.blase-denkt, .blase-wartet { border-color: var(--gelb-rand); background: var(--gelb-hell); }
.blase-krank { border-color: var(--blau-rand); background: var(--blau-hell); }
.blase-abgereist { border-color: var(--rand-stark); background: var(--karte2); }
.blase-titel { font-weight: 800; font-size: 1.15rem; margin-bottom: .2rem; }
.blase-text { font-size: 1rem; line-height: 1.55; }

/* Aligato-Karte in der Seitenleiste */
.aligato-karte {
  background: var(--karte); border: 2px solid var(--rand); border-radius: 20px;
  padding: .6rem .8rem; text-align: center; margin-bottom: .6rem; color: var(--tinte);
}
.aligato-karte.krank { border-color: var(--blau-rand); background: var(--blau-hell); }
.aligato-karte.abgereist { border-color: var(--rand-stark); background: var(--karte2); }
.aligato-name { font-weight: 800; font-size: 1.05rem; }
.aligato-stufe { font-size: .8rem; color: var(--gruen); font-weight: 700; }
.aligato-text { font-size: .82rem; margin-top: .2rem; line-height: 1.35; }
.aligato-wachstum { font-size: .75rem; color: var(--grau); margin-top: .25rem; }
.benutzer-zeile { font-size: .85rem; color: var(--grau); margin: .2rem 0 .4rem; }

/* Knöpfe */
.stButton button {
  border-radius: 999px; font-weight: 700; padding: .5rem 1.3rem;
  border: 2px solid var(--rand-stark); transition: transform .08s;
}
.stButton button:hover { transform: translateY(-1px); border-color: var(--rot); color: var(--rot); }
.stButton button[kind="primary"] { background: var(--rot); border-color: var(--rot); color: #fff; }
.stButton button[kind="primary"]:hover { background: var(--rot-dunkel); color: #fff; }

/* Antwortoptionen als große Kacheln */
div[role="radiogroup"] { gap: .5rem; }
div[role="radiogroup"] label {
  background: var(--karte); border: 2px solid var(--rand); border-radius: 16px;
  padding: .6rem 1rem; width: 100%;
}
div[role="radiogroup"] label:hover { border-color: var(--gruen); }
.stProgress > div > div > div > div { background: var(--rot); }

/* Zeichen-Zerlegung (Bausteine eines Wortes) */
.zeichen-zeile {
  display: flex; gap: .5rem; justify-content: center; flex-wrap: wrap; margin: .8rem 0 .2rem;
}
.zeichen-kachel {
  background: var(--papier); border: 2px solid var(--rand); border-radius: 14px;
  padding: .35rem .7rem; min-width: 64px; text-align: center; color: var(--tinte);
}
.zk-zeichen { font-family: 'Noto Sans JP', sans-serif; font-size: 1.7rem; line-height: 1.3; }
.zk-info { font-size: .78rem; color: var(--grau); }

/* Karteikarte */
.karteikarte {
  background: var(--karte); border-radius: 28px; padding: 2rem 1.5rem; min-height: 300px;
  text-align: center; border: 2px solid var(--rand); margin: .6rem 0 1rem; color: var(--tinte);
  box-shadow: 0 10px 0 var(--rand), 0 14px 30px var(--schatten);
  display: flex; flex-direction: column; justify-content: center;
}
.karteikarte.rueckseite { background: var(--karte2); border-color: var(--gelb-rand); }
.karte-kopf { display: flex; gap: .6rem; justify-content: center; align-items: center; }
.karte-schrift { font-size: .78rem; color: var(--gruen); font-weight: 800; letter-spacing: .1em;
  text-transform: uppercase; }
.karte-jp { font-family: 'Noto Sans JP', sans-serif; font-size: 4rem; line-height: 1.6; }
.karte-jp rt { font-size: .32em; color: var(--rot); }
.karte-romaji { color: var(--grau); font-style: italic; font-size: 1.2rem; }
.karte-de { font-size: 2rem; font-weight: 800; margin: .3rem 0; }
.karte-frage { color: var(--grau); margin-top: 1rem; }
.karte-esel { margin-top: .8rem; font-size: .95rem; }

/* Lernkartei: drei Fächer als Kästen mit Balken */
.faecher { display: flex; gap: .6rem; margin: .4rem 0 .8rem; }
.fach {
  flex: 1; background: var(--karte); border: 2px solid var(--rand); border-radius: 16px;
  padding: .5rem .7rem; color: var(--tinte); position: relative;
}
.fach.aktiv { border-color: var(--rot); box-shadow: 0 0 0 4px var(--rot-hell); }
.fach-kopf { display: flex; justify-content: space-between; align-items: baseline; }
.fach-name { font-weight: 800; }
.fach-zahl { font-size: 1.4rem; font-weight: 800; }
.fach-text { font-size: .75rem; color: var(--grau); }
.fach-balken { height: 8px; border-radius: 999px; background: var(--rand); margin-top: .35rem; }
.fach-balken div { height: 8px; border-radius: 999px; }
.fach-1 .fach-balken div { background: var(--rot); }
.fach-2 .fach-balken div { background: var(--gold); }
.fach-3 .fach-balken div { background: var(--gruen); }

/* Lernpfad */
/* Die Knoten sind nur ANZEIGE (kein Knopf): flach, ohne 3D-Kante und Schatten,
   damit niemand versucht, darauf zu klicken. Klicken kann man nur den Knopf rechts. */
.pfad-knoten {
  width: 60px; height: 60px; border-radius: 50%; display: flex; align-items: center;
  justify-content: center; font-size: 1.7rem; margin: 0 auto; cursor: default;
  user-select: none; border: 2px dashed transparent;
}
.pfad-aktiv { background: var(--rot-hell); color: var(--rot); border-color: var(--rot); }
.pfad-fertig {
  background: transparent; color: var(--gruen); font-weight: 800; border-color: var(--gruen-rand);
  border-style: solid;
}
.pfad-gesperrt {
  background: transparent; color: var(--gesperrt-text); font-size: 1.3rem;
  border-color: var(--gesperrt); border-style: solid;
}
.pfad-nummer { text-align: center; font-size: .75rem; color: var(--grau); margin-top: .3rem; }
.pfad-titel { font-weight: 800; font-size: 1.15rem; margin-top: .6rem; color: var(--tinte); }
.pfad-neu { color: var(--gold); font-weight: 800; font-size: .85rem; }
.kapitel-kopf {
  display: flex; align-items: center; gap: .8rem; margin: 1.2rem 0 .4rem; color: var(--tinte);
  background: var(--karte); border: 2px solid var(--rand); border-radius: 18px; padding: .6rem 1rem;
}
.kapitel-symbol { font-family: 'Noto Sans JP', sans-serif; font-size: 2rem; color: var(--rot); }
.kapitel-titel { font-weight: 800; font-size: 1.15rem; }
.kapitel-text { color: var(--grau); font-size: .88rem; }

/* NEUE Wörter und Zeichen deutlich markieren (goldener Rahmen + Abzeichen) */
.neu-badge {
  display: inline-block; font-size: .8rem; font-weight: 800; letter-spacing: .05em;
  padding: .2rem .75rem; border-radius: 999px; color: #7A4B00;
  background: linear-gradient(90deg, #FFE08A, #FFC94D); box-shadow: 0 2px 0 #E0A92E;
}
.aufgabe.neu, .karteikarte.neu, .kana-karte.neu {
  border: 3px solid var(--gold); box-shadow: 0 0 0 6px var(--gold-hell), 0 8px 30px var(--schatten);
}

/* Lernstreak */
.streak {
  display: flex; align-items: center; gap: .6rem; background: var(--karte); color: var(--tinte);
  border: 2px solid var(--rand); border-radius: 16px; padding: .5rem .8rem; margin: .4rem 0 .8rem;
}
.streak.aktiv { border-color: #FFC94D; background: var(--gelb-hell); }
.streak-flamme { font-size: 1.8rem; filter: grayscale(.6); }
.streak.aktiv .streak-flamme { filter: none; }
.streak-zusatz { font-size: .78rem; color: var(--grau); }

/* Einführung beim ersten Start */
.schrift-vergleich { display: flex; gap: .6rem; flex-wrap: wrap; margin: .6rem 0 1rem; }
.schrift-box {
  flex: 1; min-width: 150px; background: var(--karte); border: 2px solid var(--rand);
  border-radius: 18px; padding: .8rem 1rem; color: var(--tinte);
}
.schrift-box .gross { font-family: 'Noto Sans JP', sans-serif; font-size: 2rem; }
.schrift-box b { display: block; margin-top: .2rem; }
.schrift-box small { color: var(--grau); }
.beispiel-satz {
  font-family: 'Noto Sans JP', sans-serif; font-size: 2rem; text-align: center;
  background: var(--karte); border-radius: 18px; padding: .6rem; border: 2px solid var(--rand);
}
.s-kanji { color: var(--rot); } .s-hira { color: var(--s-hira); } .s-kata { color: var(--s-kata); }

/* Zeichentabelle */
.kana-zeile { display: flex; gap: .45rem; flex-wrap: wrap; margin: .2rem 0 .6rem; }
.kana-kachel {
  width: 64px; text-align: center; border-radius: 14px; padding: .3rem 0;
  border: 2px solid var(--rand); background: var(--karte); color: var(--tinte);
}
.kana-kachel.breit { width: 96px; }
.kana-kachel.breit .kana-romaji { font-size: .7rem; line-height: 1.2; }
.kana-zeichen { font-family: 'Noto Sans JP', sans-serif; font-size: 1.8rem; line-height: 1.3; }
.kana-romaji { font-size: .8rem; color: var(--grau); }
.kana-lernen { background: var(--gelb-hell); border-color: var(--gelb-rand); }
.kana-sicher { background: var(--gruen-hell); border-color: var(--gruen-rand); }
.kana-legende { font-size: .8rem; color: var(--grau); margin-bottom: .6rem; }
.kana-legende span { display: inline-block; width: 12px; height: 12px; border-radius: 4px;
  margin: 0 .25rem 0 .8rem; vertical-align: middle; border: 2px solid var(--rand); }

/* Zeichen-Aufgabe */
.kana-karte {
  background: var(--karte); border-radius: 28px; padding: 1.4rem 1.5rem; text-align: center;
  border: 2px solid var(--rand); margin: .6rem 0 1rem; color: var(--tinte);
  box-shadow: 0 8px 30px var(--schatten);
}
.kana-gross { font-family: 'Noto Sans JP', sans-serif; font-size: 6rem; line-height: 1.3; }
.kana-gross.latein {
  font-family: 'M PLUS Rounded 1c', sans-serif; font-size: 3.4rem; font-weight: 800;
}
.kana-unter { font-size: 1.05rem; margin-top: .2rem; }

/* Station geschafft: Auswahl, wie es weitergeht */
.geschafft {
  background: var(--gruen-hell); border: 3px solid var(--gruen); border-radius: 24px;
  padding: 1rem 1.2rem; text-align: center; color: var(--tinte); margin: .6rem 0;
}
.geschafft-titel { font-size: 1.4rem; font-weight: 800; }
.geschafft-text { color: var(--grau); }

/* Memory: Die Knöpfe sind die Karten. Streamlit gibt jedem Element mit
   key="mem_…" die CSS-Klasse "st-key-mem_…" – darüber gestalten wir sie. */
[class*="st-key-mem_"] button {
  min-height: 96px; border-radius: 18px; background: var(--karte);
  border: 2px solid var(--rand-stark); box-shadow: 0 5px 0 var(--rand-stark);
}
[class*="st-key-mem_"] button p { font-size: 1.35rem; font-weight: 800; }
[class*="st-key-mem_"][class*="_zu"] button {
  background: var(--gruen); border-color: var(--gruen); box-shadow: 0 5px 0 #3B7A3B;
}
[class*="st-key-mem_"][class*="_zu"] button p { font-size: 2rem; }
[class*="st-key-mem_"][class*="_offen"] button {
  border-color: var(--gold); background: var(--gelb-hell);
}
[class*="st-key-mem_"][class*="_falsch"] button {
  border-color: var(--rot); background: var(--rot-hell);
}
[class*="st-key-mem_"][class*="_gefunden"] button {
  border-color: var(--gruen-rand); background: var(--gruen-hell); box-shadow: none; opacity: .85;
}
[class*="st-key-mem_"][class*="_seitejp"] button p { font-family: 'Noto Sans JP', sans-serif; }
/* Streamlit kürzt Knopftexte sonst mit „…“ ab (eine Zeile, overflow hidden).
   Im Memory muss das ganze Wort lesbar sein -> umbrechen statt abschneiden. */
[class*="st-key-mem_"] button div, [class*="st-key-mem_"] button p {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
}
[class*="st-key-mem_"] button p { overflow-wrap: anywhere; line-height: 1.25; }
[class*="st-key-mem_"][class*="_lang"] button p { font-size: 1.05rem; }
[class*="st-key-mem_"][class*="_sehrlang"] button p { font-size: .9rem; }

/* Zeichenblöcke: die Knöpfe heißen "blk_…" */
.bloecke-anzeige {
  font-family: 'Noto Sans JP', sans-serif; font-size: 3rem; text-align: center; min-height: 4.6rem;
  background: var(--papier); border: 3px dashed var(--rand-stark); border-radius: 18px;
  margin: .4rem 0 .6rem; letter-spacing: .08em; color: var(--tinte);
}
.bloecke-leer { color: var(--leer); }
[class*="st-key-blk_"] button p { font-family: 'Noto Sans JP', sans-serif; font-size: 1.6rem; }
[class*="st-key-blk_"] button { min-height: 64px; border-radius: 16px; }

/* Dialog */
.dialog {
  background: var(--karte); border: 2px solid var(--rand); border-radius: 24px;
  padding: 1rem 1.2rem; margin: .6rem 0 1rem; color: var(--tinte);
}
.dialog-titel { font-weight: 800; font-size: 1.1rem; margin-bottom: .6rem; }
.dialog-zeile { display: flex; gap: .6rem; align-items: flex-start; margin: .45rem 0; }
.dialog-zeile.du { flex-direction: row-reverse; }
.dialog-wer {
  font-size: .75rem; font-weight: 800; color: var(--grau); min-width: 4.5rem;
  padding-top: .55rem; text-align: center;
}
.dialog-blase {
  background: var(--papier); border-radius: 16px; padding: .45rem .8rem; max-width: 78%;
}
.dialog-zeile.du .dialog-blase { background: var(--gruen-hell); }
.dialog-jp { font-family: 'Noto Sans JP', sans-serif; font-size: 1.35rem; line-height: 2.1; }
.dialog-jp rt { font-size: .5em; color: var(--rot); }
.dialog-de { font-size: .85rem; color: var(--grau); }
.luecke {
  background: var(--gold-hell); border-bottom: 3px solid var(--gold); padding: 0 .25em;
  border-radius: 6px; font-weight: 700;
}
.luecke.ok { background: var(--gruen-hell); border-color: var(--gruen); }
.luecke.falsch { background: var(--rot-hell); border-color: var(--rot); }

/* Wortschatz */
.wort-karte {
  background: var(--karte); border: 2px solid var(--rand); border-radius: 18px;
  padding: .8rem 1rem; margin: .4rem 0; color: var(--tinte);
}
.wort-karte .jp { font-family: 'Noto Sans JP', sans-serif; font-size: 2.2rem; }
.wort-karte rt { font-size: .4em; color: var(--rot); }

/* Eigene Tabellen und Balkendiagramme (ohne pandas, siehe render.py) */
.tabelle {
  width: 100%; border-collapse: separate; border-spacing: 0; background: var(--karte);
  border: 2px solid var(--rand); border-radius: 16px; overflow: hidden; margin: .3rem 0 1rem;
  color: var(--tinte);
}
.tabelle th { background: var(--tabelle-kopf); text-align: left; padding: .45rem .7rem;
  font-size: .85rem; }
.tabelle td { padding: .4rem .7rem; border-top: 1px solid var(--rand); font-size: .95rem; }
.balken-diagramm { margin: .3rem 0 1rem; color: var(--tinte); }
.balken-zeile { display: flex; align-items: center; gap: .6rem; margin: .25rem 0; }
.balken-name { width: 9.5rem; flex-shrink: 0; font-size: .88rem; }
.balken-spur { flex: 1; background: var(--rand); border-radius: 999px; height: 14px; }
.balken { height: 14px; border-radius: 999px; }
.balken-wert { width: 2rem; text-align: right; font-weight: 800; font-size: .9rem; }

/* Handy und schmale Fenster: Aligato über der Sprechblase statt daneben,
   kleinere Schrift bei großen Zeichen. */
@media (max-width: 760px) {
  .block-container, [data-testid="stMainBlockContainer"] { padding-top: 4.2rem; }
  .ari-zeile { flex-direction: column; align-items: stretch; gap: .3rem; }
  .ari-zeile .aligato { width: 80px; margin: 0 auto; }
  .blase::before { display: none; }
  .hero { padding: 1rem; justify-content: center; text-align: center; }
  .satz { font-size: 1.9rem; }
  .karte-jp { font-size: 3rem; }
  .kana-gross { font-size: 4.5rem; }
  .faecher { flex-direction: column; }
  .dialog-blase { max-width: 100%; }
  .balken-name { width: 6.5rem; }
  /* Memory: zwei kompakte Spalten statt aller Karten untereinander.
     Jede Reihe hat 4 Spalten; durch „wrap“ und 50 % Breite werden daraus 2 × 2. */
  [class*="st-key-memfeld_"] [data-testid="stHorizontalBlock"] {
    flex-wrap: wrap !important; gap: .5rem !important;
  }
  [class*="st-key-memfeld_"] [data-testid="stColumn"] {
    flex: 1 1 calc(50% - .5rem) !important;
    width: calc(50% - .5rem) !important;
    min-width: calc(50% - .5rem) !important;
  }
  [class*="st-key-memfeld_"] [data-testid="stVerticalBlock"] { gap: .5rem; }
  [class*="st-key-mem_"] button { min-height: 3.4rem; padding: .2rem .4rem; }
  [class*="st-key-mem_"] button p { font-size: 1.1rem; }
  [class*="st-key-mem_"][class*="_zu"] button p { font-size: 1.6rem; }
  [class*="st-key-mem_"][class*="_lang"] button p { font-size: .9rem; }
  [class*="st-key-mem_"][class*="_sehrlang"] button p { font-size: .8rem; }
}

/* Anmeldung */
.anmelde-kopf { text-align: center; margin-bottom: .6rem; color: var(--tinte); }
.anmelde-kopf h1 { font-size: 2.2rem; font-weight: 800; margin: .2rem 0 0; padding: 0; }
.anmelde-kopf h1 span { color: var(--rot); }
.anmelde-kopf p { color: var(--grau); margin: .2rem 0 0; }
"""


def farben(dunkel: bool) -> dict[str, str]:
    """Der passende Farbsatz (hell oder dunkel)."""
    return DUNKEL if dunkel else HELL


def _variablen(werte: dict[str, str]) -> str:
    return "\n".join(f"  --{name}: {wert};" for name, wert in werte.items())


def css(dunkel: bool = False) -> str:
    """Das komplette CSS als <style>-Block – mit beiden Farbsätzen.

    Args:
        dunkel: Vermutung des Servers, ob gerade der Darkmode läuft
                (st.context.theme.type). Gilt, bis das Skript THEMA_JS im
                Browser das tatsächliche Farbschema gemeldet hat.

    Das Skript THEMA_JS setzt am Seitenanfang data-arigato-theme="dark" oder
    "light". Diese Regeln sind stärker als :root allein – deshalb passt sich die
    Gestaltung beim Umschalten des Farbschemas SOFORT an, ohne Neuladen.
    """
    return (
        "<style>\n"
        f":root {{\n{_variablen(farben(dunkel))}\n}}\n"
        f':root[data-arigato-theme="light"] {{\n{_variablen(HELL)}\n}}\n'
        f':root[data-arigato-theme="dark"] {{\n{_variablen(DUNKEL)}\n}}\n'
        f"{_REGELN}\n</style>"
    )


# Kleines Skript, das im Browser erkennt, ob Streamlit gerade hell oder dunkel ist.
# Streamlit färbt den Text der App passend zum Farbschema: heller Text = Darkmode.
# Das Skript läuft in einem unsichtbaren Rahmen (st.components.v1.html) und setzt
# am Seitenanfang data-arigato-theme – darauf reagiert das CSS oben.
THEMA_JS = r"""<script>
const seite = window.parent.document;
// Streamlit kennzeichnet jede Seite als Englisch (<html lang="en">). Browser mit
// deutscher Sprache (Chrome, Edge, Handys) bieten dann an, die Seite zu „übersetzen“,
// oder tun es automatisch. Die Übersetzung tauscht Texte im Seitenaufbau aus – danach
// stürzt die Oberfläche mit „NotFoundError: removeChild“ ab. Deshalb: Seite als
// Deutsch kennzeichnen und die automatische Übersetzung abschalten.
const html = seite.documentElement;
html.setAttribute("lang", "de");
html.setAttribute("translate", "no");
html.classList.add("notranslate");
if (!seite.querySelector('meta[name="google"]')) {
  const meta = seite.createElement("meta");
  meta.name = "google";
  meta.content = "notranslate";
  seite.head.appendChild(meta);
}
function farbschemaPruefen() {
  const app = seite.querySelector(".stApp");
  if (!app) return;
  const [r, g, b] = getComputedStyle(app).color.match(/\d+/g).map(Number);
  const textIstHell = 0.299 * r + 0.587 * g + 0.114 * b > 128;
  seite.documentElement.setAttribute("data-arigato-theme", textIstHell ? "dark" : "light");
}
farbschemaPruefen();
setInterval(farbschemaPruefen, 400);
</script>"""

# Für ältere Stellen im Code, die noch das helle CSS direkt importieren.
CSS = css(False)


def nach_oben_js(kennung: str) -> str:
    """Skript, das den Hauptbereich der App nach oben scrollt.

    Args:
        kennung: wechselt bei jeder neuen Ansicht. Sie steht nur als Kommentar im
                 Skript – so ist der Text jedes Mal anders, und Streamlit führt das
                 Skript wirklich neu aus (gleiche Inhalte würde es wiederverwenden).
    """
    return f"""<script>
// Ansicht: {kennung.replace("*/", "")}
const bereich = window.parent.document.querySelector('[data-testid="stMain"]');
if (bereich) {{ bereich.scrollTo({{ top: 0 }}); }}
window.parent.scrollTo({{ top: 0 }});
</script>"""

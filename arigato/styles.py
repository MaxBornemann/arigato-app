"""Gestaltung der App (CSS).

Farbidee: warmes Papier-Weiß wie Washi-Papier, Rot wie die japanische
Flagge (für Hervorhebungen) und Grün für Ari.
"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=M+PLUS+Rounded+1c:wght@400;700;800&family=Noto+Sans+JP:wght@400;700&display=swap');

:root {
  --rot: #D7263D;
  --gruen: #4E9A4E;
  --gruen-hell: #E6F4DA;
  --papier: #FBF7F0;
  --tinte: #2B2B2B;
  --grau: #8A8378;
}

.stApp { background: var(--papier); }
html, body, [class*="css"], .stMarkdown, .stButton button, .stRadio label {
  font-family: 'M PLUS Rounded 1c', 'Noto Sans JP', sans-serif;
}
.block-container { max-width: 820px; padding-top: 2rem; }

/* Kopfbereich der Startseite */
.hero {
  display: flex; align-items: center; gap: 1.5rem;
  background: #fff; border-radius: 28px; padding: 1.5rem 2rem;
  box-shadow: 0 8px 30px rgba(80, 60, 30, .08);
  border: 2px solid #F1E8DA; margin-bottom: 1.2rem;
}
.hero h1 { font-size: 2.4rem; font-weight: 800; margin: 0; color: var(--tinte); }
.hero h1 span { color: var(--rot); }
.hero p { margin: .3rem 0 0; color: var(--grau); font-size: 1.05rem; }

/* Infokarten */
.karte {
  background: #fff; border-radius: 20px; padding: 1.1rem 1.3rem;
  border: 2px solid #F1E8DA; height: 100%;
}
.karte h4 { margin: 0 0 .4rem; color: var(--gruen); font-weight: 800; }
.karte p, .karte li { color: var(--tinte); font-size: .97rem; margin: 0; }

/* Die Aufgabe */
.aufgabe {
  background: #fff; border-radius: 28px; padding: 2rem 1.5rem 1.4rem;
  text-align: center; border: 2px solid #F1E8DA;
  box-shadow: 0 8px 30px rgba(80, 60, 30, .08); margin: .6rem 0 1rem;
}
.satz {
  font-family: 'Noto Sans JP', sans-serif; font-size: 2.6rem;
  line-height: 2.2; color: var(--tinte); letter-spacing: .05em;
}
.satz rt { font-size: .38em; color: var(--rot); letter-spacing: 0; }
.ziel {
  background: linear-gradient(transparent 62%, #FFD6DB 62%);
  border-bottom: 4px solid var(--rot); padding: 0 .1em; font-weight: 700;
}
.romaji { color: var(--grau); font-size: 1.15rem; font-style: italic; margin-top: .2rem; }
.deutsch { color: var(--gruen); font-size: 1.05rem; margin-top: .4rem; font-weight: 700; }
.frage { font-size: 1.15rem; font-weight: 700; margin-top: 1rem; color: var(--tinte); }

.badges { display: flex; gap: .4rem; justify-content: center; margin-bottom: .6rem; }
.badge {
  font-size: .78rem; padding: .2rem .7rem; border-radius: 999px;
  background: var(--gruen-hell); color: var(--gruen); font-weight: 700;
}
.badge.rot { background: #FFE3E6; color: var(--rot); }

/* Ari mit Sprechblase */
.ari-zeile { display: flex; align-items: center; gap: 1rem; margin: .6rem 0; }
.aligato { flex-shrink: 0; filter: drop-shadow(0 6px 10px rgba(0,0,0,.08)); }
.blase {
  position: relative; background: #fff; border-radius: 22px; padding: 1rem 1.2rem;
  border: 2px solid #F1E8DA; flex: 1;
}
.blase::before {
  content: ""; position: absolute; left: -12px; top: 40%;
  border: 10px solid transparent; border-right-color: #F1E8DA;
}
.blase-froh { border-color: #BFE3A8; background: #F5FBEF; }
.blase-traurig { border-color: #F6C1C8; background: #FFF6F7; }
.blase-denkt, .blase-wartet { border-color: #F5DFA8; background: #FFFBEF; }
.blase-krank { border-color: #B9D4E6; background: #F3F9FD; }
.blase-abgereist { border-color: #E8DCCB; background: #FFFDF5; }

/* Aligato-Karte in der Seitenleiste */
.aligato-karte {
  background: #fff; border: 2px solid #F1E8DA; border-radius: 20px; padding: .6rem .8rem;
  text-align: center; margin-bottom: .6rem;
}
.aligato-karte.krank { border-color: #B9D4E6; background: #F3F9FD; }
.aligato-karte.abgereist { border-color: #E8DCCB; background: #FFFDF5; }
.aligato-name { font-weight: 800; font-size: 1.05rem; }
.aligato-stufe { font-size: .8rem; color: var(--gruen); font-weight: 700; }
.aligato-text { font-size: .82rem; color: var(--tinte); margin-top: .2rem; line-height: 1.35; }
.aligato-wachstum { font-size: .75rem; color: var(--grau); margin-top: .25rem; }

/* Einführung beim ersten Start */
.schrift-vergleich { display: flex; gap: .6rem; flex-wrap: wrap; margin: .6rem 0 1rem; }
.schrift-box {
  flex: 1; min-width: 150px; background: #fff; border: 2px solid #F1E8DA; border-radius: 18px;
  padding: .8rem 1rem;
}
.schrift-box .gross { font-family: 'Noto Sans JP', sans-serif; font-size: 2rem; }
.schrift-box b { display: block; margin-top: .2rem; }
.schrift-box small { color: var(--grau); }
.beispiel-satz { font-family: 'Noto Sans JP', sans-serif; font-size: 2rem; text-align: center;
  background: #fff; border-radius: 18px; padding: .6rem; border: 2px solid #F1E8DA; }
.s-kanji { color: #D7263D; } .s-hira { color: #2F6B2F; } .s-kata { color: #2E6FB7; }

/* Kapitel im Lernpfad */
.kapitel-kopf {
  display: flex; align-items: center; gap: .8rem; margin: 1.2rem 0 .4rem;
  background: #fff; border: 2px solid #F1E8DA; border-radius: 18px; padding: .6rem 1rem;
}
.kapitel-symbol { font-family: 'Noto Sans JP', sans-serif; font-size: 2rem; color: var(--rot); }
.kapitel-titel { font-weight: 800; font-size: 1.15rem; }
.kapitel-text { color: var(--grau); font-size: .88rem; }

/* Zeichenblöcke: die Knöpfe heißen "blk_…" (siehe app.py) */
.bloecke-anzeige {
  font-family: 'Noto Sans JP', sans-serif; font-size: 3rem; text-align: center; min-height: 4.6rem;
  background: var(--papier); border: 3px dashed #E8DCCB; border-radius: 18px; margin: .4rem 0 .6rem;
  letter-spacing: .08em;
}
.bloecke-leer { color: #D9CDBB; }
[class*="st-key-blk_"] button p { font-family: 'Noto Sans JP', sans-serif; font-size: 1.6rem; }
[class*="st-key-blk_"] button { min-height: 64px; border-radius: 16px; }

/* Dialog */
.dialog { background: #fff; border: 2px solid #F1E8DA; border-radius: 24px; padding: 1rem 1.2rem;
  margin: .6rem 0 1rem; }
.dialog-titel { font-weight: 800; font-size: 1.1rem; margin-bottom: .6rem; }
.dialog-zeile { display: flex; gap: .6rem; align-items: flex-start; margin: .45rem 0; }
.dialog-zeile.du { flex-direction: row-reverse; }
.dialog-wer { font-size: .75rem; font-weight: 800; color: var(--grau); min-width: 4.5rem;
  padding-top: .55rem; text-align: center; }
.dialog-blase {
  background: var(--papier); border-radius: 16px; padding: .45rem .8rem; max-width: 78%;
}
.dialog-zeile.du .dialog-blase { background: var(--gruen-hell); }
.dialog-jp { font-family: 'Noto Sans JP', sans-serif; font-size: 1.35rem; line-height: 2.1; }
.dialog-jp rt { font-size: .5em; color: var(--rot); }
.dialog-de { font-size: .85rem; color: var(--grau); }
.luecke { background: #FFF3C4; border-bottom: 3px solid #F2B705; padding: 0 .25em;
  border-radius: 6px; font-weight: 700; }
.luecke.ok { background: var(--gruen-hell); border-color: var(--gruen); }
.luecke.falsch { background: #FFE3E6; border-color: var(--rot); }

/* Wortschatz */
.wort-karte { background: #fff; border: 2px solid #F1E8DA; border-radius: 18px;
  padding: .8rem 1rem; margin: .4rem 0; }
.wort-karte .jp { font-family: 'Noto Sans JP', sans-serif; font-size: 2.2rem; }
.wort-karte rt { font-size: .4em; color: var(--rot); }
.kana-kachel.breit { width: 96px; }
.kana-kachel.breit .kana-romaji { font-size: .7rem; line-height: 1.2; }
.blase-titel { font-weight: 800; font-size: 1.15rem; margin-bottom: .2rem; }
.blase-text { font-size: 1rem; line-height: 1.55; }

/* Knöpfe */
.stButton button {
  border-radius: 999px; font-weight: 700; padding: .5rem 1.3rem;
  border: 2px solid #E8DCCB; transition: transform .08s;
}
.stButton button:hover { transform: translateY(-1px); border-color: var(--rot); color: var(--rot); }
.stButton button[kind="primary"] {
  background: var(--rot); border-color: var(--rot); color: #fff;
}
.stButton button[kind="primary"]:hover { background: #B81E33; color: #fff; }

/* Antwortoptionen als große Kacheln */
div[role="radiogroup"] { gap: .5rem; }
div[role="radiogroup"] label {
  background: #fff; border: 2px solid #F1E8DA; border-radius: 16px;
  padding: .6rem 1rem; width: 100%;
}
div[role="radiogroup"] label:hover { border-color: var(--gruen); }

/* Stufen-Punkte in der Seitenleiste */
.fortschritt-zeile {
  display: flex; justify-content: space-between; align-items: center;
  padding: .25rem 0; font-size: .95rem;
}
.fortschritt-zeile .jp { font-family: 'Noto Sans JP', sans-serif; font-size: 1.1rem; }
.punkte { color: var(--gruen); letter-spacing: .1em; }
.stProgress > div > div > div > div { background: var(--rot); }
/* Zeichen-Zerlegung (Bausteine eines Wortes) */
.zeichen-zeile {
  display: flex; gap: .5rem; justify-content: center; flex-wrap: wrap; margin: .8rem 0 .2rem;
}
.zeichen-kachel {
  background: var(--papier); border: 2px solid #F1E8DA; border-radius: 14px;
  padding: .35rem .7rem; min-width: 64px; text-align: center;
}
.zk-zeichen { font-family: 'Noto Sans JP', sans-serif; font-size: 1.7rem; line-height: 1.3; }
.zk-info { font-size: .78rem; color: var(--grau); }

/* Karteikarte */
.karteikarte {
  background: #fff; border-radius: 28px; padding: 2rem 1.5rem; min-height: 300px;
  text-align: center; border: 2px solid #F1E8DA; margin: .6rem 0 1rem;
  box-shadow: 0 10px 0 #F1E8DA, 0 14px 30px rgba(80, 60, 30, .10);
  display: flex; flex-direction: column; justify-content: center;
}
.karteikarte.rueckseite { background: #FFFCF6; border-color: #F5DFA8; }
.karte-schrift { font-size: .78rem; color: var(--gruen); font-weight: 800; letter-spacing: .1em;
  text-transform: uppercase; }
.karte-jp { font-family: 'Noto Sans JP', sans-serif; font-size: 4rem; line-height: 1.6; }
.karte-jp rt { font-size: .32em; color: var(--rot); }
.karte-romaji { color: var(--grau); font-style: italic; font-size: 1.2rem; }
.karte-de { font-size: 2rem; font-weight: 800; color: var(--tinte); margin: .3rem 0; }
.karte-frage { color: var(--grau); margin-top: 1rem; }
.karte-esel { margin-top: .8rem; font-size: .95rem; color: var(--tinte); }
.faecher { display: flex; gap: .5rem; justify-content: center; margin: .4rem 0; }
.fach { background: #fff; border: 2px solid #F1E8DA; border-radius: 12px; padding: .3rem .8rem;
  font-size: .85rem; }

/* Lernpfad */
.pfad-knoten {
  width: 72px; height: 72px; border-radius: 50%; display: flex; align-items: center;
  justify-content: center; font-size: 2rem; margin: 0 auto;
  border-bottom: 6px solid rgba(0,0,0,.15);
}
.pfad-aktiv { background: var(--rot); color: #fff; box-shadow: 0 0 0 6px #FFD6DB; }
.pfad-fertig { background: var(--gruen); color: #fff; font-weight: 800; }
.pfad-gesperrt { background: #E9E2D6; color: #9C9384; font-size: 1.5rem; }
.pfad-nummer { text-align: center; font-size: .75rem; color: var(--grau); margin-top: .3rem; }
.pfad-linie { width: 6px; height: 26px; background: #E9E2D6; border-radius: 3px; margin: 0 auto; }
.pfad-titel { font-weight: 800; font-size: 1.15rem; margin-top: .6rem; }
.pfad-text { color: var(--grau); font-size: .92rem; }
.pfad-neu { color: #B7791F; font-weight: 800; font-size: .85rem; }
.schrift-titel { font-weight: 800; font-size: 1.25rem; margin: 1.2rem 0 .3rem; }
.schrift-titel .jp {
  font-family: 'Noto Sans JP', sans-serif; color: var(--rot); margin-right: .3rem;
}

/* Romaji über Kana-Wörtern (Stufe „Furigana“ bei Hiragana/Katakana) */
.satz rt.rt-romaji { font-family: 'M PLUS Rounded 1c', sans-serif; font-style: italic; }

/* NEUE Wörter und Zeichen deutlich markieren (goldener Rahmen + Abzeichen) */
.neu-badge {
  display: inline-block; font-size: .8rem; font-weight: 800; letter-spacing: .05em;
  padding: .2rem .75rem; border-radius: 999px; color: #7A4B00;
  background: linear-gradient(90deg, #FFE08A, #FFC94D); box-shadow: 0 2px 0 #E0A92E;
}
.badge.neu { background: linear-gradient(90deg, #FFE08A, #FFC94D); color: #7A4B00; }
.aufgabe.neu, .karteikarte.neu, .kana-karte.neu {
  border: 3px solid #F2B705; box-shadow: 0 0 0 6px #FFF3C4, 0 8px 30px rgba(80, 60, 30, .08);
}
.neu-pille {
  font-size: .68rem; font-weight: 800; color: #7A4B00; background: #FFE08A;
  border-radius: 999px; padding: .05rem .45rem; margin-left: .3rem; vertical-align: middle;
}
.karte-kopf { display: flex; gap: .6rem; justify-content: center; align-items: center; }

/* Lernstreak */
.streak {
  display: flex; align-items: center; gap: .6rem; background: #fff;
  border: 2px solid #F1E8DA; border-radius: 16px; padding: .5rem .8rem; margin: .4rem 0 .8rem;
}
.streak.aktiv { border-color: #FFC94D; background: #FFFBEF; }
.streak-flamme { font-size: 1.8rem; filter: grayscale(.6); }
.streak.aktiv .streak-flamme { filter: none; }
.streak-text { font-size: 1rem; }
.streak-zusatz { font-size: .78rem; color: var(--grau); }

/* Eigene Tabellen und Balkendiagramme (ohne pandas, siehe render.py) */
.tabelle {
  width: 100%; border-collapse: separate; border-spacing: 0; background: #fff;
  border: 2px solid #F1E8DA; border-radius: 16px; overflow: hidden; margin: .3rem 0 1rem;
}
.tabelle th { background: #F3EBDD; text-align: left; padding: .45rem .7rem; font-size: .85rem; }
.tabelle td { padding: .4rem .7rem; border-top: 1px solid #F1E8DA; font-size: .95rem; }
.balken-diagramm { margin: .3rem 0 1rem; }
.balken-zeile { display: flex; align-items: center; gap: .6rem; margin: .25rem 0; }
.balken-name { width: 9.5rem; flex-shrink: 0; font-size: .88rem; }
.balken-spur { flex: 1; background: #F1E8DA; border-radius: 999px; height: 14px; }
.balken { height: 14px; border-radius: 999px; }
.balken-wert { width: 2rem; text-align: right; font-weight: 800; font-size: .9rem; }

/* Hiragana-Tabelle */
.kana-zeile { display: flex; gap: .45rem; flex-wrap: wrap; margin: .2rem 0 .6rem; }
.kana-kachel {
  width: 64px; text-align: center; border-radius: 14px; padding: .3rem 0;
  border: 2px solid #F1E8DA; background: #fff;
}
.kana-zeichen { font-family: 'Noto Sans JP', sans-serif; font-size: 1.8rem; line-height: 1.3; }
.kana-romaji { font-size: .8rem; color: var(--grau); }
.kana-neu { background: #fff; }
.kana-lernen { background: #FFF6D6; border-color: #F5DFA8; }
.kana-sicher { background: var(--gruen-hell); border-color: #BFE3A8; }
.kana-legende { font-size: .8rem; color: var(--grau); margin-bottom: .6rem; }
.kana-legende span { display: inline-block; width: 12px; height: 12px; border-radius: 4px;
  margin: 0 .25rem 0 .8rem; vertical-align: middle; border: 2px solid #F1E8DA; }

/* Hiragana-Aufgabe */
.kana-karte {
  background: #fff; border-radius: 28px; padding: 1.4rem 1.5rem; text-align: center;
  border: 2px solid #F1E8DA; margin: .6rem 0 1rem;
  box-shadow: 0 8px 30px rgba(80, 60, 30, .08);
}
.kana-gross { font-family: 'Noto Sans JP', sans-serif; font-size: 6rem; line-height: 1.3; }
.kana-gross.latein {
  font-family: 'M PLUS Rounded 1c', sans-serif; font-size: 4rem; font-weight: 800;
}
.kana-unter { font-size: 1.05rem; color: var(--tinte); margin-top: .2rem; }

/* Memory: die Knöpfe sind die Karten. Streamlit gibt jedem Element mit
   key="mem_…" die CSS-Klasse "st-key-mem_…" – darüber gestalten wir sie. */
[class*="st-key-mem_"] button {
  min-height: 96px; border-radius: 18px; background: #fff;
  border: 2px solid #E8DCCB; box-shadow: 0 5px 0 #E8DCCB;
}
[class*="st-key-mem_"] button p { font-size: 1.35rem; font-weight: 800; }
[class*="st-key-mem_"][class*="_zu"] button { background: var(--gruen); border-color: var(--gruen);
  box-shadow: 0 5px 0 #3B7A3B; }
[class*="st-key-mem_"][class*="_zu"] button p { font-size: 2rem; }
[class*="st-key-mem_"][class*="_offen"] button { border-color: #F2B705; background: #FFFBEF; }
[class*="st-key-mem_"][class*="_falsch"] button { border-color: var(--rot); background: #FFF6F7; }
[class*="st-key-mem_"][class*="_gefunden"] button {
  border-color: #BFE3A8; background: var(--gruen-hell); box-shadow: none; opacity: .85;
}
[class*="st-key-mem_"][class*="_seitejp"] button p { font-family: 'Noto Sans JP', sans-serif; }
</style>
"""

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
.ari { flex-shrink: 0; filter: drop-shadow(0 6px 10px rgba(0,0,0,.08)); }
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
.blase-denkt { border-color: #F5DFA8; background: #FFFBEF; }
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
</style>
"""

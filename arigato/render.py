"""HTML-Bausteine für die Oberfläche: Sätze mit Furigana, Karten, Dialoge und Aligato.

Streamlit kann von Haus aus keine Furigana anzeigen. HTML hat dafür aber
das <ruby>-Element: <ruby>水<rt>みず</rt></ruby> zeigt „みず“ klein über „水“.
Diese Funktionen erzeugen nur Text (HTML), daher sind sie ohne Streamlit testbar.
"""

from __future__ import annotations

import json
import re
from html import escape

from arigato.content import Dialog, Segment, Word
from arigato.lektion import DialogErgebnis

NEU_BADGE = '<span class="neu-badge">✨ NEU</span>'
KREISZAHLEN = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫"


def _compact(html: str) -> str:
    """Entfernt Zeilenumbrüche und Einrückungen.

    Wichtig: Markdown (das Streamlit nutzt) deutet eingerückte Zeilen und
    Leerzeilen sonst als Codeblock – dann würde das HTML als Text erscheinen.
    """
    return " ".join(zeile.strip() for zeile in html.splitlines() if zeile.strip())


def simple_markdown(text: str) -> str:
    """Wandelt **fett** und *kursiv* in HTML um – alles andere wird escaped.

    Nötig, weil Markdown innerhalb unseres eigenen HTML-Blocks nicht
    automatisch umgewandelt wird.
    """
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)


# ---------------------------------------------------------------------------
# Sätze
# ---------------------------------------------------------------------------


def _segmente_html(segmente: tuple[Segment, ...] | list[Segment], furigana: bool) -> str:
    """Segmente als HTML, Kanji mit <ruby>-Furigana (wenn gewünscht)."""
    teile = []
    for seg in segmente:
        text = escape(seg.text)
        if furigana and seg.lesung:
            text = f"<ruby>{text}<rt>{escape(seg.lesung)}</rt></ruby>"
        teile.append(text)
    return "".join(teile)


def sentence_html(word: Word, furigana: bool, romaji: bool) -> str:
    """Baut den japanischen Satz als HTML. Das Zielwort wird rot markiert.

    Args:
        word:     das Wort mit seinem Beispielsatz
        furigana: Lesung über den Kanji anzeigen?
        romaji:   Umschrift unter dem Satz anzeigen?

    Bei Hiragana- und Katakana-Wörtern gibt es keine Kanji, über die man
    Furigana schreiben könnte. Damit die Stufe „Furigana“ trotzdem hilft,
    steht dort stattdessen die Romaji-Umschrift klein über dem Zielwort.
    """
    teile = []
    i = 0
    segmente = word.satz
    while i < len(segmente):
        if not segmente[i].ziel:
            teile.append(_segmente_html([segmente[i]], furigana))
            i += 1
            continue
        # Alle Segmente des Zielworts (z. B. 食 + べる) zusammen markieren
        ziel = []
        while i < len(segmente) and segmente[i].ziel:
            ziel.append(segmente[i])
            i += 1
        inhalt = _segmente_html(ziel, furigana)
        if furigana and not word.has_kanji:
            inhalt = f'<ruby>{inhalt}<rt class="rt-romaji">{escape(word.romaji)}</rt></ruby>'
        teile.append(f'<span class="ziel">{inhalt}</span>')

    html = f'<div class="satz" lang="ja">{"".join(teile)}</div>'
    if romaji:
        html += f'<div class="romaji">{escape(word.satz_romaji)}</div>'
    return html


def word_html(word: Word, furigana: bool = True, groesse: str = "") -> str:
    """Nur das Wort (ohne Satz), Kanji mit Furigana. `groesse`: CSS-Klasse."""
    ziel = [s for s in word.satz if s.ziel]
    return f'<span class="jp {groesse}" lang="ja">{_segmente_html(ziel, furigana)}</span>'


def characters_html(teile: tuple[tuple[str, str], ...]) -> str:
    """Zeigt die Zerlegung eines Wortes in Zeichen als kleine Kacheln.

    Bei Kanji steht unter jedem Zeichen seine Bedeutung, bei Kana die Umschrift.
    So sehen Lernende, aus welchen Bausteinen ein Wort besteht.
    """
    if not teile:
        return ""
    kacheln = "".join(
        f'<div class="zeichen-kachel"><div class="zk-zeichen" lang="ja">{escape(z)}</div>'
        f'<div class="zk-info">{escape(info)}</div></div>'
        for z, info in teile
    )
    return f'<div class="zeichen-zeile">{kacheln}</div>'


# ---------------------------------------------------------------------------
# Karteikarte
# ---------------------------------------------------------------------------


def flashcard_html(
    word: Word,
    rueckseite: bool,
    richtung: str = "jp",
    neu: bool = False,
    frage: str = "",
    zerlegung: tuple[tuple[str, str], ...] = (),
) -> str:
    """Baut eine Karteikarte.

    Args:
        word:       das Wort auf der Karte
        rueckseite: False = Vorderseite (Frage), True = Rückseite (Lösung)
        richtung:   "jp" = Japanisch -> Deutsch, "de" = Deutsch -> Japanisch
        neu:        True = Karte wurde noch nie geübt (deutliche Markierung)
        frage:      eigener Fragetext (sonst ein passender Standardtext)
        zerlegung:  Zeichen-Kacheln für die Rückseite
    """
    kopf = f'<div class="karte-schrift">{escape(word.schrift)}</div>'
    if neu:
        kopf = f'<div class="karte-kopf">{NEU_BADGE}{kopf}</div>'
    klasse = "karteikarte neu" if neu else "karteikarte"

    if not rueckseite:
        if richtung == "de":
            inhalt = f'<div class="karte-de">{escape(word.bedeutung)}</div>'
            frage = frage or "Wie heißt das auf Japanisch?"
        else:
            inhalt = f'<div class="karte-jp" lang="ja">{escape(word.wort)}</div>'
            frage = frage or "Was bedeutet das – und wie liest man es?"
        return _compact(f"""
<div class="{klasse}">
  {kopf}
  {inhalt}
  <div class="karte-frage">{escape(frage)}</div>
</div>""")

    esel = f'<div class="karte-esel">💡 {escape(word.merkhilfe)}</div>' if word.merkhilfe else ""
    return _compact(f"""
<div class="{klasse} rueckseite">
  {kopf}
  <div class="karte-jp">{word_html(word, furigana=word.has_kanji)}</div>
  <div class="karte-romaji">{escape(word.romaji)}</div>
  <div class="karte-de">{escape(word.bedeutung)}</div>
  {characters_html(zerlegung)}
  {esel}
</div>""")


FACH_NAMEN = {1: ("Neu & schwierig", "kommt oft"), 2: ("Im Lernen", "ab und zu"),
              3: ("Sitzt", "selten")}  # fmt: skip


def faecher_html(anzahl: dict[int, int], aktuelles_fach: int | None = None) -> str:
    """Die drei Fächer der Lernkartei als Kästen mit Zahl, Erklärung und Balken.

    Args:
        anzahl:         Fach -> Anzahl Karten, z. B. {1: 5, 2: 3, 3: 1}
        aktuelles_fach: Fach der gerade gezeigten Karte (wird hervorgehoben)
    """
    gesamt = sum(anzahl.values()) or 1  # nie durch 0 teilen
    kaesten = []
    for fach, (name, haeufigkeit) in FACH_NAMEN.items():
        n = anzahl.get(fach, 0)
        aktiv = " aktiv" if fach == aktuelles_fach else ""
        hier = " · ⬅ diese Karte" if fach == aktuelles_fach else ""
        kaesten.append(
            f'<div class="fach fach-{fach}{aktiv}"><div class="fach-kopf">'
            f'<span class="fach-name">Fach {fach}</span><span class="fach-zahl">{n}</span></div>'
            f'<div class="fach-text">{name} · {haeufigkeit}{hier}</div>'
            f'<div class="fach-balken"><div style="width:{100 * n / gesamt:.0f}%"></div>'
            "</div></div>"
        )
    return f'<div class="faecher">{"".join(kaesten)}</div>'


# ---------------------------------------------------------------------------
# Lernpfad, Streak, Tabellen
# ---------------------------------------------------------------------------


def path_node_html(symbol: str, zustand: str, beschriftung: str) -> str:
    """Ein runder Knoten im Lernpfad.

    Args:
        zustand: "fertig", "aktiv" oder "gesperrt" (bestimmt Farbe und Symbol)
    """
    anzeige = {"fertig": "✓", "gesperrt": "🔒"}.get(zustand, symbol)
    return (
        f'<div class="pfad-knoten pfad-{zustand}"><span>{escape(anzeige)}</span></div>'
        f'<div class="pfad-nummer">{escape(beschriftung)}</div>'
    )


def streak_html(tage: int, heute_schon: bool) -> str:
    """Kleine Anzeige des Lernstreaks: 🔥 3 Tage in Folge."""
    if tage == 0:
        text = "Starte heute deinen Lernstreak!"
    else:
        einheit = "Tag" if tage == 1 else "Tage"
        text = f"<b>{tage} {einheit}</b> in Folge"
    zusatz = (
        "Heute schon gelernt ✓"
        if heute_schon
        else ("Lerne heute, damit dein Streak weiterläuft!" if tage else "")
    )
    klasse = "streak aktiv" if heute_schon else "streak"
    return (
        f'<div class="{klasse}"><span class="streak-flamme">🔥</span>'
        f'<div><div class="streak-text">{text}</div>'
        f'<div class="streak-zusatz">{zusatz}</div></div></div>'
    )


def table_html(zeilen: list[dict[str, object]]) -> str:
    """Baut eine einfache Tabelle. Die Schlüssel der ersten Zeile sind die Spaltenköpfe.

    Warum selbst gebaut? st.dataframe braucht das Paket „pandas“. Auf manchen
    Windows-Rechnern blockiert „Smart App Control“ dessen Programmdateien –
    dann stürzt die Seite ab. Einfaches HTML funktioniert dagegen überall.
    """
    if not zeilen:
        return ""
    spalten = list(zeilen[0])
    kopf = "".join(f"<th>{escape(str(s))}</th>" for s in spalten)
    koerper = "".join(
        "<tr>" + "".join(f"<td>{escape(str(z.get(s, '')))}</td>" for s in spalten) + "</tr>"
        for z in zeilen
    )
    return f'<table class="tabelle"><thead><tr>{kopf}</tr></thead><tbody>{koerper}</tbody></table>'


def bars_html(daten: list[tuple[str, int]], farbe: str = "var(--gruen)") -> str:
    """Waagerechtes Balkendiagramm (aus demselben Grund wie table_html ohne pandas).

    Args:
        daten: Liste aus (Beschriftung, Wert), z. B. [("Volle Hilfe", 3), ...]
    """
    groesster = max((wert for _, wert in daten), default=0) or 1  # nie durch 0 teilen
    zeilen = "".join(
        f'<div class="balken-zeile"><div class="balken-name">{escape(name)}</div>'
        f'<div class="balken-spur"><div class="balken" style="width:{100 * wert / groesster:.0f}%;'
        f'background:{farbe}"></div></div><div class="balken-wert">{wert}</div></div>'
        for name, wert in daten
    )
    return f'<div class="balken-diagramm">{zeilen}</div>'


# ---------------------------------------------------------------------------
# Schriftzeichen
# ---------------------------------------------------------------------------


def kana_row_html(zeichen: list[tuple[str, str, str]], kanji: bool = False) -> str:
    """Eine Zeile der Zeichentabelle als Kacheln.

    Args:
        zeichen: Liste aus (Zeichen, Antwort, Status). Status ist "neu",
                 "lernen" oder "sicher" und bestimmt die Farbe der Kachel.
        kanji:   breitere Kacheln, weil Bedeutungen länger sind als Romaji
    """
    breit = " breit" if kanji else ""
    kacheln = "".join(
        f'<div class="kana-kachel kana-{escape(status)}{breit}">'
        f'<div class="kana-zeichen" lang="ja">{escape(z)}</div>'
        f'<div class="kana-romaji">{escape(r)}</div></div>'
        for z, r, status in zeichen
    )
    return f'<div class="kana-zeile">{kacheln}</div>'


def kana_card_html(gross: str, unter: str = "", neu: bool = False, japanisch: bool = True) -> str:
    """Große Karte für eine Zeichen-Aufgabe.

    Args:
        gross:     was groß in der Mitte steht (Zeichen, Romaji oder Bedeutung)
        unter:     kleiner Text darunter (z. B. die Lösung, darf **fett** enthalten)
        neu:       True = neues Zeichen (deutliche Markierung)
        japanisch: True = `gross` ist ein japanisches Zeichen (andere Schrift)
    """
    klasse = "kana-karte neu" if neu else "kana-karte"
    badge = NEU_BADGE if neu else ""
    schrift = "kana-gross" if japanisch else "kana-gross latein"
    lang = ' lang="ja"' if japanisch else ""
    unter_html = f'<div class="kana-unter">{simple_markdown(unter)}</div>' if unter else ""
    return (
        f'<div class="{klasse}">{badge}<div class="{schrift}"{lang}>{escape(gross)}</div>'
        f"{unter_html}</div>"
    )


def blocks_display_html(gebaut: str) -> str:
    """Anzeige des Wortes, das gerade aus Zeichenblöcken gebaut wird."""
    inhalt = escape(gebaut) if gebaut else '<span class="bloecke-leer">？</span>'
    return f'<div class="bloecke-anzeige" lang="ja">{inhalt}</div>'


# ---------------------------------------------------------------------------
# Dialog
# ---------------------------------------------------------------------------


def dialog_html(
    dialog: Dialog,
    words_by_id: dict[str, Word],
    ergebnis: DialogErgebnis | None = None,
) -> str:
    """Zeigt einen Dialog. Lücken erscheinen als ①, ② … oder – nach dem
    Prüfen – mit dem richtigen Wort (grün) bzw. falsch + richtig (rot).
    """
    nummer = 0
    zeilen_html = []
    for zeile in dialog.zeilen:
        teile = []
        for seg in zeile.segmente:
            if seg.luecke is None:
                teile.append(_segmente_html([seg], furigana=True))
                continue
            loesung = words_by_id[seg.luecke]
            if ergebnis is None:
                zahl = KREISZAHLEN[nummer] if nummer < len(KREISZAHLEN) else str(nummer + 1)
                teile.append(f'<span class="luecke">（{zahl}）</span>')
            elif ergebnis.richtig[nummer]:
                teile.append(f'<span class="luecke ok">{word_html(loesung)}</span>')
            else:
                gewaehlt = ergebnis.gewaehlt[nummer]
                falsch = words_by_id[gewaehlt].wort if gewaehlt in words_by_id else "—"
                teile.append(
                    f'<span class="luecke falsch"><s>{escape(falsch)}</s> → '
                    f"{word_html(loesung)}</span>"
                )
            nummer += 1
        du = " du" if zeile.wer == "Du" else ""
        deutsch = (
            f'<div class="dialog-de">{escape(zeile.deutsch)}</div>' if ergebnis is not None else ""
        )
        zeilen_html.append(
            f'<div class="dialog-zeile{du}"><div class="dialog-wer">{escape(zeile.wer)}</div>'
            f'<div class="dialog-blase"><div class="dialog-jp" lang="ja">{"".join(teile)}</div>'
            f"{deutsch}</div></div>"
        )
    return (
        f'<div class="dialog"><div class="dialog-titel">💬 {escape(dialog.titel)}</div>'
        f"{''.join(zeilen_html)}</div>"
    )


def dialog_audio_text(dialog: Dialog, words_by_id: dict[str, Word]) -> str:
    """Der ganze Dialog in Kana (Lücken mit den richtigen Wörtern) – zum Vorlesen."""
    saetze = []
    for zeile in dialog.zeilen:
        text = "".join(
            words_by_id[s.luecke].lesung if s.luecke else (s.lesung or s.text)
            for s in zeile.segmente
        )
        saetze.append(text)
    return "　".join(saetze)


# ---------------------------------------------------------------------------
# Audio (Sprachausgabe des Browsers)
# ---------------------------------------------------------------------------


# Gemeinsames JavaScript für alle 🔊-Knöpfe (einzelner Knopf und Vokabeltabelle).
#
# Warum so viel Aufwand? Die Sprachausgabe kommt vom Browser bzw. Gerät, und die
# verhalten sich unterschiedlich:
#   - Firefox (und manche Handys) laden ihre Stimmen erst NACH dem Seitenaufbau.
#     Wer sofort klickt, bekäme sonst die Standardstimme (z. B. Deutsch).
#   - iPhone/iPad sprechen nur, wenn speak() DIREKT im Klick aufgerufen wird.
#     Deshalb warten wir nur dann kurz, wenn gerade noch etwas vorgelesen wird.
#   - Chrome schneidet nach cancel() den Anfang des nächsten Textes ab -> 150 ms Pause.
#   - Firefox nutzt nur die Stimmen des Betriebssystems. Ist dort keine japanische
#     Stimme installiert, bleibt es stumm -> wir zeigen dann einen Hinweis.
_KEINE_STIMME = (
    "Keine japanische Stimme auf diesem Gerät. Tipp: Chrome oder Edge benutzen "
    "oder eine japanische Stimme installieren (❓ Fragen & Theorie → „Audio“)."
)
_VORLESEN_JS = """
const sprache = window.speechSynthesis;
let stimmen = [];
function stimmenLaden() { if (sprache) { stimmen = sprache.getVoices() || []; } }
if (sprache) {
  stimmenLaden();
  if (sprache.addEventListener) { sprache.addEventListener("voiceschanged", stimmenLaden); }
}
function japanischeStimme() {
  const ja = stimmen.filter(v => (v.lang || "").toLowerCase().replace("_", "-").startsWith("ja"));
  return ja.find(v => v.localService) || ja[0];  // lokale Stimme klappt auch offline
}
function sprechen(text, tempo, hinweis) {
  const satz = new SpeechSynthesisUtterance(text);
  satz.lang = "ja-JP";
  satz.rate = tempo;
  const stimme = japanischeStimme();
  if (stimme) { satz.voice = stimme; hinweis.textContent = ""; }
  else if (stimmen.length > 0) { hinweis.textContent = KEINE_STIMME; }
  satz.onerror = (e) => {
    if (e.error !== "interrupted" && e.error !== "canceled") {
      hinweis.textContent = "Vorlesen hat nicht geklappt (" + e.error + "). Bitte nochmal tippen.";
    }
  };
  if (sprache.paused) { sprache.resume(); }
  sprache.speak(satz);
}
function vorlesen(text, tempo, hinweis) {
  if (!sprache || typeof SpeechSynthesisUtterance === "undefined") {
    hinweis.textContent = "Dein Browser kann nicht vorlesen.";
    return;
  }
  if (stimmen.length === 0) { stimmenLaden(); }
  if (sprache.speaking || sprache.pending) {
    sprache.cancel();
    setTimeout(() => sprechen(text, tempo, hinweis), 150);
  } else if (stimmen.length === 0) {
    // Stimmen noch nicht geladen (v. a. Firefox): kurz darauf warten.
    let fertig = false;
    const los = () => {
      if (fertig) { return; }
      fertig = true;
      stimmenLaden();
      sprechen(text, tempo, hinweis);
    };
    if (sprache.addEventListener) {
      sprache.addEventListener("voiceschanged", los, { once: true });
    }
    setTimeout(los, 700);
  } else {
    sprechen(text, tempo, hinweis);  // direkt im Klick – wichtig für iPhone/iPad
  }
}
"""

# Farben für die Bausteine im eigenen Rahmen (iframe): Dort wirkt das CSS der
# App nicht, deshalb übernehmen wir das Farbschema per JavaScript (THEMA_JS).
_THEMA_SYNC_JS = """
function farbenAnpassen() {
  let thema = null;
  try { thema = window.parent.document.documentElement.getAttribute("data-arigato-theme"); }
  catch (e) { return; }
  if (thema) { document.body.classList.toggle("dunkel", thema === "dark"); }
}
farbenAnpassen();
setInterval(farbenAnpassen, 400);
"""

_RAHMEN_CSS = """
body { margin: 0; font-family: 'M PLUS Rounded 1c', 'Noto Sans JP', sans-serif;
  --rand: #E8DCCB; --hinten: #FFFFFF; --schrift: #2B2B2B; --grau: #8A8378;
  --linie: #F1E8DA; --kopf: #F3EBDD; color: var(--schrift); background: transparent; }
body.dunkel { --rand: #4A453C; --hinten: #26241F; --schrift: #EDE7DC; --grau: #A79F92;
  --linie: #3A362F; --kopf: #322F29; }
.knopf { border: 2px solid var(--rand); background: var(--hinten); color: var(--schrift);
  border-radius: 999px; padding: 6px 16px; font-weight: 700; font-size: 15px; cursor: pointer;
  font-family: inherit; }
.hinweis { font-size: 12px; color: var(--grau); }
"""


def audio_html(
    text: str, beschriftung: str = "Anhören", dunkel: bool = False, tempo: float = 0.85
) -> str:
    """Eine kleine HTML-Seite mit einem 🔊-Knopf, der `text` auf Japanisch vorliest.

    Die Stimme kommt aus dem Browser (Web Speech API) – es werden keine
    Audiodateien gebraucht. Ist keine japanische Stimme installiert, erscheint
    ein Hinweis. Die Seite wird in app.py mit st.components.v1.html eingebunden.

    Args:
        tempo: Sprechgeschwindigkeit (1.0 = normal). Einzelne Zeichen lesen wir
               langsamer vor (0.7), damit sie nicht abgehackt klingen.
    """
    return f"""<style>{_RAHMEN_CSS}</style>
<body class="{"dunkel" if dunkel else ""}">
<div style="display:flex;align-items:center;gap:8px">
<button id="knopf" class="knopf">🔊 {escape(beschriftung)}</button>
<span id="hinweis" class="hinweis"></span></div>
<script>
const KEINE_STIMME = {json.dumps(_KEINE_STIMME)};
{_VORLESEN_JS}
{_THEMA_SYNC_JS}
document.getElementById("knopf").onclick = () =>
  vorlesen({json.dumps(text)}, {json.dumps(float(tempo))}, document.getElementById("hinweis"));
</script></body>"""


def vokabel_tabelle_html(
    zeilen: list[dict[str, object]], vorlesen_texte: list[str], dunkel: bool = False
) -> str:
    """Eine Tabelle mit einem 🔊-Knopf in jeder Zeile (für die Wortschatzliste).

    Alles steckt in EINEM Rahmen (iframe) – 250 einzelne Audio-Knöpfe wären
    250 Rahmen und würden die Seite sehr langsam machen.

    Args:
        zeilen: wie bei table_html; die Schlüssel der ersten Zeile sind die Spaltenköpfe
        vorlesen_texte: je Zeile der Text, der vorgelesen wird (gleiche Reihenfolge)
    """
    if not zeilen:
        return ""
    spalten = list(zeilen[0])
    kopf = "".join(f"<th>{escape(str(s))}</th>" for s in spalten)

    def zeile(z: dict[str, object], text: str) -> str:
        # Der 🔊-Knopf steht direkt HINTER dem Wort in der ersten Spalte.
        erste, *rest = spalten
        knopf = (
            f'<button class="knopf klein" data-text="{escape(text)}" '
            f'aria-label="{escape(text)} anhören">🔊</button>'
        )
        zellen = f'<td><span class="wort">{escape(str(z.get(erste, "")))}</span> {knopf}</td>'
        zellen += "".join(f"<td>{escape(str(z.get(s, '')))}</td>" for s in rest)
        return f"<tr>{zellen}</tr>"

    koerper = "".join(zeile(z, text) for z, text in zip(zeilen, vorlesen_texte, strict=True))
    return f"""<style>{_RAHMEN_CSS}
.huelle {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: separate; border-spacing: 0; background: var(--hinten);
  border: 2px solid var(--linie); border-radius: 16px; overflow: hidden; }}
th {{ background: var(--kopf); text-align: left; padding: .45rem .6rem; font-size: .85rem;
}}
td {{ padding: .35rem .6rem; border-top: 1px solid var(--linie); font-size: .95rem;
  white-space: nowrap; }}
.wort {{ font-family: 'Noto Sans JP', sans-serif; font-size: 1.1rem; }}
.klein {{ padding: 1px 8px; font-size: 13px; margin-left: 4px; vertical-align: middle; }}
.hinweis {{ display: block; min-height: 1em; margin: 0 0 4px; }}
</style>
<body class="{"dunkel" if dunkel else ""}">
<span id="hinweis" class="hinweis"></span>
<div class="huelle"><table><thead><tr>{kopf}</tr></thead><tbody>{koerper}</tbody></table></div>
<script>
const KEINE_STIMME = {json.dumps(_KEINE_STIMME)};
{_VORLESEN_JS}
{_THEMA_SYNC_JS}
document.querySelectorAll("button[data-text]").forEach(knopf => {{
  knopf.onclick = () => vorlesen(knopf.dataset.text, 0.85, document.getElementById("hinweis"));
}});
</script></body>"""


# ---------------------------------------------------------------------------
# Maskottchen „Aligato“ – ein freundlicher Alligator (Wortspiel mit ありがとう)
# Selbst gezeichnet als SVG, damit keine Bilddateien nötig sind.
#
# Zwei Dinge verändern sein Aussehen:
#   wachstum (0–5): Ei, Baby, Kind, Jugendlich, Erwachsen, Reisebereit
#   stimmung:       hallo, froh, denkt, traurig, wartet, krank, abgereist
# ---------------------------------------------------------------------------

_AUGEN = {
    "froh": """
      <path d="M66 50 Q75 40 84 50" stroke="#1E2B1E" stroke-width="4" fill="none"
            stroke-linecap="round"/>
      <path d="M116 50 Q125 40 134 50" stroke="#1E2B1E" stroke-width="4" fill="none"
            stroke-linecap="round"/>""",
    "denkt": """
      <circle cx="75" cy="48" r="13" fill="#fff"/><circle cx="125" cy="48" r="13" fill="#fff"/>
      <circle cx="79" cy="43" r="6" fill="#1E2B1E"/><circle cx="129" cy="43" r="6" fill="#1E2B1E"/>
      <circle cx="81" cy="41" r="2" fill="#fff"/><circle cx="131" cy="41" r="2" fill="#fff"/>""",
    "traurig": """
      <circle cx="75" cy="50" r="13" fill="#fff"/><circle cx="125" cy="50" r="13" fill="#fff"/>
      <circle cx="75" cy="54" r="6" fill="#1E2B1E"/><circle cx="125" cy="54" r="6" fill="#1E2B1E"/>
      <path d="M62 44 L86 37" stroke="#2F6B2F" stroke-width="4" stroke-linecap="round"/>
      <path d="M138 44 L114 37" stroke="#2F6B2F" stroke-width="4" stroke-linecap="round"/>
      <path d="M140 62 q4 8 0 12 q-4 -4 0 -12z" fill="#7EC8E3"/>""",
    "hallo": """
      <circle cx="75" cy="48" r="13" fill="#fff"/><circle cx="125" cy="48" r="13" fill="#fff"/>
      <circle cx="76" cy="49" r="6.5" fill="#1E2B1E"/>
      <circle cx="124" cy="49" r="6.5" fill="#1E2B1E"/>
      <circle cx="78" cy="46" r="2.2" fill="#fff"/>
      <circle cx="126" cy="46" r="2.2" fill="#fff"/>""",
    "krank": """
      <path d="M64 52 Q75 46 86 52" stroke="#1E2B1E" stroke-width="3.5" fill="none"
            stroke-linecap="round"/>
      <path d="M114 52 Q125 46 136 52" stroke="#1E2B1E" stroke-width="3.5" fill="none"
            stroke-linecap="round"/>
      <path d="M66 58 L84 58 M116 58 L134 58" stroke="#5F7F5F" stroke-width="2"/>""",
}
_AUGEN["wartet"] = _AUGEN["denkt"]

_MUND = {
    "froh": '<path d="M48 106 Q100 136 152 106" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="#B5384A" stroke-linejoin="round"/>',
    "hallo": '<path d="M48 106 Q100 130 152 106" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="none" stroke-linecap="round"/>',
    "denkt": '<path d="M70 112 Q100 107 130 114" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="none" stroke-linecap="round"/>',
    "traurig": '<path d="M62 120 Q100 104 138 120" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="none" stroke-linecap="round"/>',
    "krank": '<path d="M64 116 q9 -6 18 0 t18 0 t18 0 t18 0" stroke="#1E2B1E" '
    'stroke-width="3" fill="none" stroke-linecap="round"/>'
    '<rect x="112" y="108" width="44" height="7" rx="3.5" fill="#fff" stroke="#9AA59A"/>'
    '<circle cx="158" cy="111.5" r="5" fill="#D7263D"/>',
}
_MUND["wartet"] = _MUND["denkt"]

_EXTRA = {
    "denkt": '<text x="160" y="40" font-size="30" font-weight="700" fill="#D7263D">?</text>',
    "froh": '<text x="156" y="38" font-size="22" fill="#F2B705">★</text>'
    '<text x="22" y="52" font-size="16" fill="#F2B705">★</text>',
    "hallo": "",
    "traurig": "",
    "wartet": '<text x="152" y="40" font-size="26">⏰</text>',
    "krank": '<rect x="66" y="18" width="68" height="18" rx="9" fill="#7EC8E3" '
    'stroke="#4FA3C7" stroke-width="2"/>'
    '<text x="22" y="44" font-size="18" fill="#7EC8E3">💧</text>',
}

# Körperfarben: gesund (grün) oder krank (blass)
_FARBEN = {
    "gesund": ("#4E9A4E", "#5BAA5B", "#6CBF6C", "#7FCC7F", "#DDF0C8"),
    "krank": ("#7E9A7E", "#8DAA8D", "#9DB99D", "#AFC7AF", "#E6EEDD"),
}


def _ei_svg(stimmung: str, groesse: int) -> str:
    """Wachstumsstufe 0: Aligato ist noch im Ei und schaut durch einen Riss."""
    augen = (
        '<path d="M80 98 Q88 92 96 98 M104 98 Q112 92 120 98" stroke="#1E2B1E" '
        'stroke-width="3" fill="none" stroke-linecap="round"/>'
        if stimmung in ("froh", "krank")
        else '<circle cx="88" cy="98" r="6" fill="#1E2B1E"/><circle cx="112" cy="98" r="6" '
        'fill="#1E2B1E"/><circle cx="90" cy="96" r="2" fill="#fff"/>'
        '<circle cx="114" cy="96" r="2" fill="#fff"/>'
    )
    extra = _EXTRA.get(stimmung, "") if stimmung in ("krank", "wartet", "denkt") else ""
    return _compact(f"""
<svg class="aligato" width="{groesse}" viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Aligato ist noch im Ei">
  <ellipse cx="100" cy="112" rx="62" ry="72" fill="#FFF6DD" stroke="#E8D9B0" stroke-width="4"/>
  <circle cx="70" cy="140" r="9" fill="#BFE3A8"/><circle cx="128" cy="150" r="7" fill="#BFE3A8"/>
  <circle cx="125" cy="70" r="6" fill="#BFE3A8"/>
  <path d="M60 88 L75 102 L88 86 L100 104 L112 86 L125 102 L140 88" stroke="#C9B98A"
        stroke-width="3" fill="#6CBF6C" stroke-linejoin="round"/>
  {augen}
  {extra}
</svg>""")


def _abgereist_svg(groesse: int) -> str:
    """Aligato ist beleidigt abgereist: Es bleibt nur ein Zettel zurück."""
    return _compact(f"""
<svg class="aligato" width="{groesse}" viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Aligato ist abgereist und hat einen Zettel hinterlassen">
  <g transform="rotate(-5 100 80)">
    <rect x="28" y="22" width="144" height="112" rx="8" fill="#FFFDF5" stroke="#E8D9B0"
          stroke-width="3"/>
    <circle cx="100" cy="30" r="6" fill="#D7263D"/>
    <text x="100" y="62" text-anchor="middle" font-size="17" font-weight="700"
          fill="#2B2B2B">Bin in Japan!</text>
    <text x="100" y="86" text-anchor="middle" font-size="13" fill="#2B2B2B">ganz allein ✈️</text>
    <text x="100" y="108" text-anchor="middle" font-size="12" fill="#8A8378">Lern was – dann</text>
    <text x="100" y="124" text-anchor="middle" font-size="12" fill="#8A8378">komm ich zurück!</text>
  </g>
  <path d="M150 168 Q178 168 192 150 Q176 172 150 178z" fill="#5BAA5B"/>
  <text x="18" y="176" font-size="22">🧳</text>
</svg>""")


def mascot_svg(stimmung: str = "hallo", groesse: int = 150, wachstum: int = 4) -> str:
    """Gibt Aligato als SVG zurück.

    Args:
        stimmung: "hallo", "froh", "denkt", "traurig", "wartet", "krank" oder
                  "abgereist" (unbekannt -> "hallo")
        groesse:  Breite in Pixeln
        wachstum: 0 = Ei, 1 = Baby, 2 = Kind, 3 = Jugendlich, 4 = Erwachsen,
                  5 = Reisebereit (mit Sonnenhut und Kamera)
    """
    if stimmung == "abgereist":
        return _abgereist_svg(groesse)
    if stimmung not in _AUGEN:
        stimmung = "hallo"
    if wachstum <= 0:
        return _ei_svg(stimmung, groesse)

    d1, d2, d3, d4, bauch = _FARBEN["krank" if stimmung == "krank" else "gesund"]
    zaehne = "".join(
        f'<path d="M{x} {108 + (40 - abs(x - 100)) // 8} l4 7 l4 -7z" fill="#fff"/>'
        for x in range(58, 140, 13)
    )
    # Zubehör je Wachstumsstufe
    stirnband = (
        '<rect x="44" y="60" width="112" height="10" rx="5" fill="#D7263D"/>'
        '<circle cx="100" cy="65" r="4" fill="#fff"/>'
        '<path d="M154 62 l18 -8 l-4 12z M154 68 l16 10 l-12 0z" fill="#D7263D"/>'
    )
    rucksack = '<rect x="150" y="122" width="30" height="40" rx="9" fill="#F2B705"/>' \
        '<path d="M150 132 h30" stroke="#C99400" stroke-width="3"/>'  # fmt: skip
    sonnenhut = (
        '<ellipse cx="100" cy="34" rx="78" ry="12" fill="#F3D9A4" stroke="#C9A86A" '
        'stroke-width="2"/><path d="M62 34 Q64 4 100 4 Q136 4 138 34z" fill="#F3D9A4" '
        'stroke="#C9A86A" stroke-width="2"/><rect x="63" y="25" width="74" height="7" '
        'fill="#D7263D"/>'
    )
    kamera = (
        '<path d="M70 120 Q100 160 130 120" stroke="#2B2B2B" stroke-width="2.5" fill="none"/>'
        '<rect x="86" y="140" width="28" height="20" rx="4" fill="#2B2B2B"/>'
        '<circle cx="100" cy="150" r="6" fill="#7EC8E3" stroke="#fff" stroke-width="2"/>'
    )
    schnuller = '<circle cx="100" cy="124" r="7" fill="#F4A6A6" stroke="#fff" stroke-width="2"/>'
    hinten = rucksack if wachstum >= 3 else ""
    kopf_extra = sonnenhut if wachstum >= 5 else (stirnband if wachstum >= 2 else "")
    vorne = kamera if wachstum >= 5 else (schnuller if wachstum == 1 else "")

    svg = f"""
<svg class="aligato" width="{groesse}" viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Maskottchen Aligato, ein Alligator">
  {hinten}
  <path d="M148 150 Q190 150 192 118 Q178 140 150 134z" fill="{d1}"/>
  <ellipse cx="100" cy="148" rx="54" ry="38" fill="{d2}"/>
  <ellipse cx="100" cy="156" rx="35" ry="25" fill="{bauch}"/>
  <ellipse cx="52" cy="146" rx="10" ry="16" fill="{d2}" transform="rotate(25 52 146)"/>
  <ellipse cx="148" cy="146" rx="10" ry="16" fill="{d2}" transform="rotate(-25 148 146)"/>
  <ellipse cx="100" cy="82" rx="60" ry="42" fill="{d3}"/>
  <circle cx="75" cy="48" r="21" fill="{d3}"/>
  <circle cx="125" cy="48" r="21" fill="{d3}"/>
  <rect x="34" y="82" width="132" height="44" rx="22" fill="{d4}"/>
  <circle cx="78" cy="90" r="5" fill="{d3}"/><circle cx="122" cy="90" r="5" fill="{d3}"/>
  <circle cx="78" cy="90" r="2.2" fill="#2F6B2F"/><circle cx="122" cy="90" r="2.2" fill="#2F6B2F"/>
  <path d="M60 46 l4 -4 l4 4 M132 46 l4 -4 l4 4 M94 52 l6 -5 l6 5" stroke="{d1}"
        stroke-width="2.5" fill="none" stroke-linecap="round"/>
  {kopf_extra}
  {_AUGEN[stimmung]}
  {_MUND[stimmung]}
  {zaehne if stimmung in ("froh", "hallo") else ""}
  <ellipse cx="48" cy="98" rx="7" ry="4" fill="#F4A6A6" opacity=".7"/>
  <ellipse cx="152" cy="98" rx="7" ry="4" fill="#F4A6A6" opacity=".7"/>
  {vorne}
  {_EXTRA[stimmung]}
</svg>"""
    return _compact(svg)


def speech_html(stimmung: str, titel: str, text: str = "", wachstum: int = 4) -> str:
    """Aligato mit Sprechblase daneben. `text` darf **fett**/*kursiv* enthalten."""
    # In Sprechblasen ist Aligato nie „abgereist“ – er erklärt ja gerade etwas.
    bild = "hallo" if stimmung == "abgereist" else stimmung
    return _compact(f"""
<div class="ari-zeile">
  {mascot_svg(bild, 120, wachstum)}
  <div class="blase blase-{escape(stimmung)}">
    <div class="blase-titel">{escape(titel)}</div>
    <div class="blase-text">{simple_markdown(text)}</div>
  </div>
</div>""")

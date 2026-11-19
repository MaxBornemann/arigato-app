"""HTML-Bausteine für die Oberfläche: Satz mit Furigana und Maskottchen Ari.

Streamlit kann von Haus aus keine Furigana anzeigen. HTML hat dafür aber
das <ruby>-Element: <ruby>水<rt>みず</rt></ruby> zeigt „みず“ klein über „水“.
Diese Funktionen erzeugen nur Text (HTML), daher sind sie ohne Streamlit testbar.
"""

from __future__ import annotations

import re
from html import escape

from arigato.content import Word


def _compact(html: str) -> str:
    """Entfernt Zeilenumbrüche und Einrückungen.

    Wichtig: Markdown (das Streamlit nutzt) deutet eingerückte Zeilen und
    Leerzeilen sonst als Codeblock – dann würde das HTML als Text erscheinen.
    """
    return " ".join(zeile.strip() for zeile in html.splitlines() if zeile.strip())


def sentence_html(word: Word, furigana: bool, romaji: bool) -> str:
    """Baut den japanischen Satz als HTML.

    Args:
        word:     das Wort mit seinem Beispielsatz
        furigana: Lesung über den Kanji anzeigen?
        romaji:   Umschrift unter dem Satz anzeigen?
    """
    teile = []
    for seg in word.satz:
        text = escape(seg.text)
        if furigana and seg.lesung:
            text = f"<ruby>{text}<rt>{escape(seg.lesung)}</rt></ruby>"
        if seg.ziel:
            text = f'<span class="ziel">{text}</span>'
        teile.append(text)

    html = f'<div class="satz" lang="ja">{"".join(teile)}</div>'
    if romaji:
        html += f'<div class="romaji">{escape(word.satz_romaji)}</div>'
    return html


def characters_html(word: Word) -> str:
    """Zeigt die Zerlegung eines Wortes in Zeichen als kleine Kacheln.

    Bei Kanji steht unter jedem Zeichen seine Bedeutung, bei Kana die Umschrift.
    So sehen Lernende, aus welchen Bausteinen ein Wort besteht.
    """
    if not word.zeichen:
        return ""
    kacheln = "".join(
        f'<div class="zeichen-kachel"><div class="zk-zeichen" lang="ja">{escape(z)}</div>'
        f'<div class="zk-info">{escape(info)}</div></div>'
        for z, info in word.zeichen
    )
    return f'<div class="zeichen-zeile">{kacheln}</div>'


def flashcard_html(word: Word, rueckseite: bool, richtung: str = "jp") -> str:
    """Baut eine Karteikarte.

    Args:
        word:       das Wort auf der Karte
        rueckseite: False = Vorderseite (Frage), True = Rückseite (Lösung)
        richtung:   "jp" = Japanisch -> Deutsch, "de" = Deutsch -> Japanisch
    """
    if not rueckseite:
        if richtung == "de":
            inhalt = f'<div class="karte-de">{escape(word.bedeutung)}</div>'
            frage = "Wie heißt das auf Japanisch?"
        else:
            inhalt = f'<div class="karte-jp" lang="ja">{escape(word.wort)}</div>'
            frage = "Was bedeutet das – und wie liest man es?"
        return _compact(f"""
<div class="karteikarte">
  <div class="karte-schrift">{escape(word.schrift)}</div>
  {inhalt}
  <div class="karte-frage">{frage}</div>
</div>""")

    furigana = word.lesung if word.has_kanji else ""
    jp = escape(word.wort)
    if furigana:
        jp = f"<ruby>{jp}<rt>{escape(furigana)}</rt></ruby>"
    return _compact(f"""
<div class="karteikarte rueckseite">
  <div class="karte-schrift">{escape(word.schrift)}</div>
  <div class="karte-jp" lang="ja">{jp}</div>
  <div class="karte-romaji">{escape(word.romaji)}</div>
  <div class="karte-de">{escape(word.bedeutung)}</div>
  {characters_html(word)}
  <div class="karte-esel">💡 {escape(word.merkhilfe)}</div>
</div>""")


def path_node_html(symbol: str, zustand: str, nummer: int) -> str:
    """Ein runder Knoten im Lernpfad.

    Args:
        zustand: "fertig", "aktiv" oder "gesperrt" (bestimmt Farbe und Symbol)
    """
    anzeige = {"fertig": "✓", "gesperrt": "🔒"}.get(zustand, symbol)
    return (
        f'<div class="pfad-knoten pfad-{zustand}"><span>{anzeige}</span></div>'
        f'<div class="pfad-nummer">Lektion {nummer}</div>'
    )


# ---------------------------------------------------------------------------
# Maskottchen „Ari“ – ein freundlicher Alligator (Wortspiel mit ありがとう)
# Selbst gezeichnet als SVG, damit keine Bilddateien nötig sind.
# ---------------------------------------------------------------------------

_AUGEN = {
    # Offene, runde Augen mit Glanzpunkt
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
}

_MUND = {
    "froh": '<path d="M48 106 Q100 136 152 106" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="#B5384A" stroke-linejoin="round"/>',
    "hallo": '<path d="M48 106 Q100 130 152 106" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="none" stroke-linecap="round"/>',
    "denkt": '<path d="M70 112 Q100 107 130 114" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="none" stroke-linecap="round"/>',
    "traurig": '<path d="M62 120 Q100 104 138 120" stroke="#1E2B1E" stroke-width="3.5" '
    'fill="none" stroke-linecap="round"/>',
}

_EXTRA = {
    "denkt": '<text x="160" y="40" font-size="30" font-weight="700" fill="#D7263D">?</text>',
    "froh": '<text x="156" y="38" font-size="22" fill="#F2B705">★</text>'
    '<text x="22" y="52" font-size="16" fill="#F2B705">★</text>',
    "hallo": "",
    "traurig": "",
}


def mascot_svg(stimmung: str = "hallo", groesse: int = 150) -> str:
    """Gibt Ari als SVG zurück.

    Args:
        stimmung: "hallo", "froh", "denkt" oder "traurig" (unbekannt -> "hallo")
        groesse:  Breite in Pixeln
    """
    if stimmung not in _AUGEN:
        stimmung = "hallo"
    zaehne = "".join(
        f'<path d="M{x} {108 + (40 - abs(x - 100)) // 8} l4 7 l4 -7z" fill="#fff"/>'
        for x in range(58, 140, 13)
    )
    svg = f"""
<svg class="ari" width="{groesse}" viewBox="0 0 200 190" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Maskottchen Ari, ein Alligator">
  <path d="M148 150 Q190 150 192 118 Q178 140 150 134z" fill="#4E9A4E"/>
  <ellipse cx="100" cy="148" rx="54" ry="38" fill="#5BAA5B"/>
  <ellipse cx="100" cy="156" rx="35" ry="25" fill="#DDF0C8"/>
  <path d="M84 146 h32 M82 158 h36 M86 170 h28" stroke="#BFDDA4" stroke-width="2"/>
  <ellipse cx="52" cy="146" rx="10" ry="16" fill="#5BAA5B" transform="rotate(25 52 146)"/>
  <ellipse cx="148" cy="146" rx="10" ry="16" fill="#5BAA5B" transform="rotate(-25 148 146)"/>
  <ellipse cx="100" cy="82" rx="60" ry="42" fill="#6CBF6C"/>
  <circle cx="75" cy="48" r="21" fill="#6CBF6C"/>
  <circle cx="125" cy="48" r="21" fill="#6CBF6C"/>
  <rect x="34" y="82" width="132" height="44" rx="22" fill="#7FCC7F"/>
  <circle cx="78" cy="90" r="5" fill="#6CBF6C"/><circle cx="122" cy="90" r="5" fill="#6CBF6C"/>
  <circle cx="78" cy="90" r="2.2" fill="#2F6B2F"/><circle cx="122" cy="90" r="2.2" fill="#2F6B2F"/>
  <path d="M38 104 l5 8 l4 -8 M153 104 l4 8 l5 -8" fill="#fff"/>
  <path d="M60 46 l4 -4 l4 4 M132 46 l4 -4 l4 4 M94 52 l6 -5 l6 5" stroke="#4E9A4E"
        stroke-width="2.5" fill="none" stroke-linecap="round"/>
  <rect x="44" y="60" width="112" height="10" rx="5" fill="#D7263D"/>
  <circle cx="100" cy="65" r="4" fill="#fff"/>
  <path d="M154 62 l18 -8 l-4 12z M154 68 l16 10 l-12 0z" fill="#D7263D"/>
  {_AUGEN[stimmung]}
  {_MUND[stimmung]}
  {zaehne if stimmung in ("froh", "hallo") else ""}
  <ellipse cx="48" cy="98" rx="7" ry="4" fill="#F4A6A6" opacity=".7"/>
  <ellipse cx="152" cy="98" rx="7" ry="4" fill="#F4A6A6" opacity=".7"/>
  {_EXTRA[stimmung]}
</svg>"""
    return _compact(svg)


def simple_markdown(text: str) -> str:
    """Wandelt **fett** und *kursiv* in HTML um – alles andere wird escaped.

    Nötig, weil Markdown innerhalb unseres eigenen HTML-Blocks nicht
    automatisch umgewandelt wird.
    """
    text = escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)


def speech_html(stimmung: str, titel: str, text: str = "") -> str:
    """Ari mit Sprechblase daneben. `text` darf **fett**/*kursiv* enthalten."""
    return _compact(f"""
<div class="ari-zeile">
  {mascot_svg(stimmung, 120)}
  <div class="blase blase-{escape(stimmung)}">
    <div class="blase-titel">{escape(titel)}</div>
    <div class="blase-text">{simple_markdown(text)}</div>
  </div>
</div>""")

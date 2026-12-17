"""Anmeldung: mit Benutzerkonto anmelden oder ein neues Konto erstellen.

Jedes Konto hat seinen eigenen Lernfortschritt. Wo er gespeichert wird
(lokal oder online), entscheidet seiten/gemeinsam.speicher().
Die Regeln für Namen und Passwörter stehen in arigato/konten.py.
"""

from __future__ import annotations

import time

import streamlit as st

from arigato.konten import hash_passwort, passwort_stimmt, pruefe_name, pruefe_passwort
from arigato.render import mascot_svg
from arigato.speicherort import KontoDaten, SpeicherError
from arigato.storage import SavedData, daten_aus_dict, daten_zu_dict, load_progress
from seiten.gemeinsam import html, settings, speicher


def anmelden(konto: KontoDaten) -> None:
    """Merkt sich das angemeldete Konto und lädt seinen Fortschritt."""
    s = st.session_state
    s.benutzer = konto.name
    try:
        s.saved = daten_aus_dict(konto.daten)
    except (AttributeError, TypeError, ValueError, KeyError):
        s.saved = SavedData(
            warnung="Dein gespeicherter Fortschritt war beschädigt – du startest neu."
        )
    s.fehlversuche = 0
    st.rerun()


def page_anmeldung() -> None:
    s = st.session_state
    s.setdefault("fehlversuche", 0)
    html(
        f'<div class="anmelde-kopf">{mascot_svg("hallo", 130, 0)}'
        "<h1>Ari<span>gato</span></h1>"
        "<p>Japanisch lesen lernen – mit Aligato, dem Alligator.</p></div>"
    )

    modus = st.segmented_control(
        "Konto",
        options=["anmelden", "registrieren"],
        format_func={"anmelden": "🔑 Anmelden", "registrieren": "✨ Neues Konto"}.get,
        default="anmelden",
        required=True,
        key="anmelde_modus",
        label_visibility="collapsed",
    )
    try:
        if modus == "anmelden":
            formular_anmelden()
        else:
            formular_registrieren()
    except SpeicherError as fehler:
        st.error(str(fehler))

    ort = speicher()
    st.caption(
        f"🔒 Dein Fortschritt wird {ort.beschreibung} gespeichert. Passwörter werden nur "
        "verschlüsselt (als Hash) abgelegt – niemand kann sie im Klartext lesen."
    )


def formular_anmelden() -> None:
    s = st.session_state
    with st.form("form_anmelden"):
        name = st.text_input("Benutzername", autocomplete="username")
        passwort = st.text_input("Passwort", type="password", autocomplete="current-password")
        los = st.form_submit_button("Anmelden", type="primary", width="stretch")
    if not los:
        return
    if not name.strip() or not passwort:
        st.warning("Bitte Benutzername und Passwort eingeben.")
        return
    konto = speicher().laden(name)
    if konto is None or not passwort_stimmt(passwort, konto.salz, konto.passwort_hash):
        # Bewusst dieselbe Meldung für „Name unbekannt“ und „Passwort falsch“:
        # So kann niemand ausprobieren, welche Namen es gibt.
        s.fehlversuche += 1
        time.sleep(min(s.fehlversuche, 5))  # jede Fehleingabe macht das Ausprobieren langsamer
        st.error("Benutzername oder Passwort ist falsch.")
        return
    anmelden(konto)


def formular_registrieren() -> None:
    alte_datei = settings.fortschritt_pfad
    with st.form("form_registrieren"):
        name = st.text_input(
            "Benutzername",
            help="3–20 Zeichen: Buchstaben, Ziffern, „-“ und „_“.",
            placeholder="z. B. anna_23",
            autocomplete="username",
        )
        # Sichtbarer Hinweis (nicht nur im ?-Symbol): Viele versuchen sonst
        # „Anna Müller“ oder eine E-Mail-Adresse und bekommen eine Fehlermeldung.
        st.caption(
            "⚠️ Keine Leerzeichen und keine Sonderzeichen (wie . @ ! ?). "
            "Erlaubt: Buchstaben, Ziffern, „-“ und „_“, 3–20 Zeichen."
        )
        passwort = st.text_input(
            "Passwort", type="password", help="Mindestens 6 Zeichen.", autocomplete="new-password"
        )
        wiederholung = st.text_input(
            "Passwort wiederholen", type="password", autocomplete="new-password"
        )
        # Auf einem Rechner, auf dem schon vor den Konten geübt wurde, kann man
        # den alten Fortschritt in das neue Konto übernehmen.
        uebernehmen = False
        if not speicher().online and alte_datei.exists():
            uebernehmen = st.checkbox("Bisherigen Fortschritt auf diesem Rechner übernehmen")
        los = st.form_submit_button("Konto erstellen", type="primary", width="stretch")
    if not los:
        return
    fehler = pruefe_name(name) or pruefe_passwort(passwort, wiederholung)
    if fehler:
        st.warning(fehler)
        return
    salz, fingerabdruck = hash_passwort(passwort)
    daten = daten_zu_dict(load_progress(alte_datei) if uebernehmen else SavedData())
    konto = KontoDaten(name=name.strip(), salz=salz, passwort_hash=fingerabdruck, daten=daten)
    if not speicher().anlegen(konto):
        st.warning("Diesen Benutzernamen gibt es schon. Bitte wähle einen anderen.")
        return
    st.session_state.meldung = f"Willkommen, {konto.name}! Dein Konto ist angelegt. 🐊"
    anmelden(konto)

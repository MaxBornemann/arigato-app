# Arigato online stellen – Schritt für Schritt

Am Ende habt ihr einen **Link** (z. B. `https://arigato-gruppe2.streamlit.app`), den ihr an
alle verschicken könnt. Niemand muss etwas installieren – die App läuft im Browser, auch
auf dem Handy. Jede Person legt sich ein eigenes Benutzerkonto an.

Ihr braucht zwei kostenlose Dienste:

| Dienst | Wofür? |
|---|---|
| **Supabase** | Online-Datenbank: speichert Benutzerkonten und Lernfortschritt dauerhaft |
| **Streamlit Community Cloud** | startet die App direkt aus eurem GitHub-Repository |

> Warum zwei Dienste? Die Streamlit Cloud löscht lokale Dateien bei jedem Neustart der App.
> Ohne Datenbank wären alle Konten und Fortschritte nach einem Neustart weg.

Dauer: ca. 15 Minuten. Die Anmeldungen bei beiden Diensten muss eine Person aus der Gruppe
selbst machen (am einfachsten jeweils „Mit GitHub anmelden“).

---

## Teil 1: Datenbank bei Supabase anlegen

1. Auf **https://supabase.com** gehen → „Start your project“ → mit GitHub anmelden.
2. **„New project“** anlegen:
   - Name: z. B. `arigato`
   - Database Password: ein sicheres Passwort ausdenken (wird hier nicht weiter gebraucht)
   - Region: **Central EU (Frankfurt)** – dann liegen die Daten in der EU
   - „Create new project“ → ca. 1–2 Minuten warten.
3. Links im Menü **„SQL Editor“** öffnen → „New query“.
4. Den kompletten Inhalt der Datei [`supabase_einrichtung.sql`](supabase_einrichtung.sql)
   hineinkopieren → **„Run“**. Es sollte „Success“ erscheinen. Damit gibt es jetzt die
   Tabelle `nutzer` (links unter „Table Editor“ zu sehen).
5. Zwei Angaben heraussuchen und kurz in einer Notiz zwischenspeichern:
   - **Project URL** (z. B. `https://abcdefgh.supabase.co`): unter „Project Settings“ →
     „Data API“ (oder oben über den Knopf „Connect“).
   - **Geheimer Schlüssel**: unter „Project Settings“ → „API Keys“. Entweder einen
     **Secret key** (beginnt mit `sb_secret_…`) oder – bei älteren Projekten – den
     **service_role**-Schlüssel (beginnt mit `eyJ…`).

> ⚠️ Der geheime Schlüssel ist wie ein Generalschlüssel zur Datenbank. **Nie** in den Code,
> nie zu GitHub, nie per Chat verschicken – er gehört nur in die Streamlit-Secrets (Teil 2).

---

## Teil 2: App bei der Streamlit Community Cloud starten

1. Auf **https://share.streamlit.io** gehen → mit GitHub anmelden.
   - Streamlit fragt nach Zugriff auf eure GitHub-Repositorys. Weil das Repository der
     Organisation **ProfReusch2026GDP** gehört, muss der Zugriff für diese Organisation
     erlaubt werden. Falls ihr dort keine Rechte habt, muss die Person mit Admin-Rechten
     (vermutlich der Professor) den Zugriff bestätigen.
2. **„Create app“** → „Deploy a public app from GitHub“ (bzw. „Yup, I have an app“).
3. Ausfüllen:
   - **Repository:** `ProfReusch2026GDP/Gruppe-02-Japanisch`
   - **Branch:** `main`
   - **Main file path:** `arigato-app/arigato-app/app.py`
   - **App URL:** z. B. `arigato-gruppe2` (wird zu `https://arigato-gruppe2.streamlit.app`)
4. **„Advanced settings“** öffnen:
   - **Python version:** 3.12
   - **Secrets:** Folgendes einfügen und mit euren Werten aus Teil 1 ausfüllen
     (Vorlage: [`.streamlit/secrets.toml.example`](../.streamlit/secrets.toml.example)):

     ```toml
     [supabase]
     url = "https://abcdefgh.supabase.co"
     key = "sb_secret_..."
     ```
5. **„Deploy“** → beim ersten Mal dauert es 2–5 Minuten, bis alles installiert ist.
6. Fertig! Den Link könnt ihr jetzt verschicken.
   - Prüft unter „Settings → Sharing“, dass **„This app is public“** eingestellt ist –
     sonst können nur eingeladene Personen die App öffnen.

**So erkennt ihr, dass die Datenbank verbunden ist:** Auf der Anmeldeseite steht unten
„Dein Fortschritt wird **online (Supabase)** gespeichert“. Steht dort „lokal auf diesem
Rechner“, stimmen die Secrets nicht (Schreibweise prüfen, dann „Reboot app“).

---

## Danach: Änderungen am Code

Die Streamlit Cloud beobachtet euer GitHub-Repository. Sobald ihr etwas auf `main`
hochladet (Push), aktualisiert sich die Online-App nach kurzer Zeit von selbst.

## Gut zu wissen

- **Schlafmodus:** Wird die App einige Tage nicht benutzt, „schläft“ sie ein. Wer sie dann
  öffnet, klickt einmal auf „Yes, get this app back up!“ und wartet etwa eine Minute.
  Konten und Fortschritt bleiben erhalten (sie liegen in Supabase).
- **Anmeldung:** Nach dem Neuladen der Seite (F5) muss man sich neu anmelden.
- **Audio:** Die Aussprache kommt aus dem Browser der Nutzer*innen. Auf Handys und in
  Chrome/Edge ist meist eine japanische Stimme vorhanden.
- **Datenschutz:** Gespeichert werden nur Benutzername, verschlüsseltes Passwort (Hash) und
  Lernfortschritt. Keine E-Mail-Adressen, keine echten Namen nötig.
- **Lokal weiterentwickeln** (PyCharm) geht wie bisher – ohne Secrets speichert die App
  dann lokal im Ordner `speicher/konten/`.

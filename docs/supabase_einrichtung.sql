-- Einrichtung der Online-Datenbank für Arigato (einmalig im Supabase „SQL Editor“ ausführen).
--
-- Eine Tabelle „nutzer“: eine Zeile pro Benutzerkonto.
--   name           Schlüssel des Kontos, klein geschrieben (z. B. „anna“)
--   anzeigename    so, wie er eingegeben wurde (z. B. „Anna“)
--   salz, passwort_hash  verschlüsseltes Passwort (das Passwort selbst wird NIE gespeichert)
--   daten          der Lernfortschritt als JSON

create table if not exists public.nutzer (
  name           text primary key,
  anzeigename    text        not null,
  salz           text        not null,
  passwort_hash  text        not null,
  daten          jsonb       not null default '{}'::jsonb,
  erstellt       timestamptz not null default now(),
  geaendert      timestamptz not null default now()
);

-- Sicherheit: „Row Level Security“ einschalten und KEINE Regeln anlegen.
-- Dann kommt niemand über die öffentliche Schnittstelle an die Tabelle –
-- nur die App mit dem geheimen Schlüssel aus den Streamlit-Secrets.
alter table public.nutzer enable row level security;

-- Zugriffsrechte: NUR die Rolle „service_role“ (= der geheime Schlüssel der App) darf
-- lesen, anlegen und ändern. Die öffentlichen Rollen „anon“ und „authenticated“ nicht.
-- (Nötig, falls beim Anlegen des Projekts „Grant API access to new tables automatically“
--  ausgeschaltet war – dann bekommt eine neue Tabelle sonst gar keine Rechte.)
revoke all on table public.nutzer from anon, authenticated;
grant select, insert, update on table public.nutzer to service_role;

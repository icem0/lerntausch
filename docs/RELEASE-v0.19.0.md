# Release v0.19.0 — Die Integrationsseite nur noch für Kinder und Eltern

## Was war los

- Unter **Einstellungen → Geräte & Dienste → LernTausch** erschien jede Aufgabe, jeder
  Aufgabensatz, jede Übung und jede Belohnung als eigener Eintrag. Bei hunderten Aufgaben
  wurde die Seite unbrauchbar.
- Dort stand außerdem der Link „Aufgabe hinzufügen“, obwohl Aufgaben auf der
  LernTausch-Seite verwaltet werden.

## Was sich ändert

- Die Integrationsseite bietet nur noch **Kind** und **Elternkonto** an.
- Aufgaben, Aufgabensätze, Übungen und Belohnungen liegen in den Eintragsdaten
  (`content`, Modul `content_store.py`). Sie werden beim Start einmalig aus den bisherigen
  Subentries übernommen; der Eintrag bleibt dabei vollständig.
- Schreiben und Zurücknehmen (Import, Bilder, Aufgabensätze, Übungen) laufen weiter über
  denselben Weg mit Rückgängig bei Fehlern.
- Neu angelegte Kinder und Eltern bleiben Subentries, weil sie Geräte und Entitäten tragen.

## Was du tun musst

Nichts. Deine Aufgaben, Sätze, Übungen und Belohnungen sind nach dem Update da, wo sie waren.
Neue Aufgaben legst du auf der **LernTausch-Seite** an: über Import (JSON oder CSV) oder den
Generator.

## Geprüft

- Unit- und Integrationstests (`pytest`), Frontend-Tests (`npm test`), Typprüfung, Lint.
- Echtes Home Assistant 2026.12.2: Migration eines Eintrags mit Aufgaben und Satz, Kind
  behält seine drei Entitäten, Seite zeigt nur Kind und Eltern, neue Aufgabe lädt den
  Eintrag neu, nach Entladen und erneutem Laden sind alle Aufgaben noch da.

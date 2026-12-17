# Release v0.19.4 — Übungen speichern, zweiter Anlauf

## Was war los

Beim Speichern einer Übung mit festen Aufgaben (hier KI-Aufgaben) kam
weiterhin:

```
exercise: unknown tasks ['ki-math-261214205525-n01', ...] or children []
```

Das Speichern prüft, ob jede gewählte Aufgabe dem Eintrag bekannt ist. Diese
Prüfung schaute bisher in **eine** Liste: v0.19.2 in die konfigurierten
Aufgaben, v0.19.3 in die Aufgaben des Zustands (die Liste, die die Seite
anbietet). Jede der beiden kann eine Aufgabe, die die Seite gerade gezeigt hat,
für einen Moment nicht enthalten.

## Was jetzt anders ist

- **Bekannt ist, was konfiguriert ist oder im Zustand steht.** Eine Aufgabe
  (und ein Kind) gilt als bekannt, wenn der Eintrag sie konfiguriert oder der
  Zustand sie hält. Eine Aufgabe, die nur noch im Zustand steht, weil ein Kind
  sie beantwortet hat, ist genauso erlaubt wie eine gerade angelegte, die der
  Coordinator noch nicht abgeleitet hat.
- **Kein halber Zustand mehr beim Aktualisieren.** Der Coordinator setzte beim
  Aktualisieren kurz den rohen gespeicherten Zustand ein und leitete die
  Aufgaben erst danach ab. Ein Befehl in genau diesem Moment sah die zuletzt
  angelegten Aufgaben nicht. Der abgeleitete Zustand wird jetzt in einem
  Schritt gesetzt.

## Nach dem Update

Home Assistant nach dem Update aus dem Marketplace **neu starten**: Erst dann
läuft der neue Code der Integration. Die Version steht unter Einstellungen →
Geräte & Dienste → LernTausch.

## Tests

- `tests/ha/test_exercise_admin.py`: eine konfigurierte Aufgabe, die der
  Zustand noch nicht hält, wird gespeichert; während `async_update` die Eltern
  anwendet, trägt der Zustand schon die konfigurierten Aufgaben.

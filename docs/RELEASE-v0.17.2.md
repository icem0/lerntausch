# LernTausch v0.17.2

**Übungen sichtbar machen: Karte, Sensoren, Ereignisse, Benachrichtigungen.**

## Neu

* **Kinderkarte**: Über der Aufgabe steht der Stand der Übung, z. B. „Mathe-Woche: 5 von
  7 richtig, noch 4 Aufgaben“. Nach dem Ende: „Geschafft! Belohnung: Tablet“ oder
  „Nicht geschafft. Neuer Anlauf ab 15:30“. Die Elternkarte zeigt das für ihr Kind.
* **Sensor je Kind und Übung**, z. B. `sensor.anna_mathe_woche_fortschritt`. Zustand
  `not_started`, `open`, `passed`, `failed` oder `expired`; Attribute `right`, `wrong`,
  `done`, `left`, `count`, `required`, `needed`, `reward`, `retry_at`.
* **Ereignisse** für Automationen: `lerntausch_exercise_started`,
  `lerntausch_exercise_passed`, `lerntausch_exercise_failed`,
  `lerntausch_exercise_expired` (mit `child_id`, `exercise_id`, `exercise`, `right`,
  `count`, `required`, `reward` …).
* **Benachrichtigungen** bei „bestanden“ und „nicht bestanden“: das Kind an sein eigenes
  Benachrichtigungsziel (mit Belohnung bzw. Zeit für den neuen Anlauf), die Eltern ohne
  Namen. Neue Schalter unter *Konfigurieren → Optionen*: „Übung beendet (Kind)“ und
  „Übung beendet (Elternteil)“, beide an.
* **Statistik** der Elternkarte: eine Tabelle je Übung (bestanden, nicht bestanden,
  verfallen). Abgelaufene Aufgaben ohne Antwort zählen nicht mehr als falsch.

## Testen

1. Nach dem Update aus dem Marketplace die Kinderkarte öffnen: Über der Aufgabe steht der
   Stand der Übung.
2. Unter *Einstellungen → Geräte & Dienste → LernTausch* beim Kind den neuen Sensor
   „<Übung> Fortschritt“ ansehen; er zählt beim Lösen mit.
3. Unter *Entwicklerwerkzeuge → Ereignisse* auf `lerntausch_exercise_passed` hören und
   eine Übung bestehen.
4. Mit Benachrichtigungsziel beim Kind: Nach dem Bestehen kommt „Geschafft! … Belohnung:
   …“ auf sein Gerät.

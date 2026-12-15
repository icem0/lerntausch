# LernTausch v0.18.1

**Übungen für Dashboards und Automationen: Sensoren und Ereignisse.**

## Neu

* **Sensor je Kind und Übung**, z. B. `sensor.anna_mathe_woche_fortschritt`. Zustand
  `not_started`, `open`, `passed`, `failed` oder `expired` (die neueste Runde); Attribute
  `right`, `wrong`, `done`, `left`, `count`, `required`, `needed`, `reward`,
  `started_at`, `finished_at`, `retry_at`. Keine Aufgaben-IDs, keine Antworten.
* **Ereignisse** `lerntausch_exercise_started`, `lerntausch_exercise_passed`,
  `lerntausch_exercise_failed`, `lerntausch_exercise_expired` mit `child_id`,
  `exercise_id`, `exercise` (Name) und denselben Zählern. Damit lässt sich z. B. eine
  Benachrichtigung „Übung bestanden“ per Automation bauen.

Eigene Benachrichtigungstexte für Übungen kommen, sobald die Benachrichtigungen auf
Deutsch lokalisiert sind. Der Stand der Übung in der Kinderkarte kam schon mit v0.18.0.

## Testen

1. Nach dem Update aus dem Marketplace unter *Einstellungen → Geräte & Dienste →
   LernTausch* beim Kind den Sensor „<Übung> Fortschritt“ ansehen; er zählt beim Lösen
   mit.
2. Unter *Entwicklerwerkzeuge → Ereignisse* auf `lerntausch_exercise_passed` hören und
   eine Übung bestehen.

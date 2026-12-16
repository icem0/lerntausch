# Release v0.18.3 — Benachrichtigungen zu Übungen

## Was sich ändert

- **Das Kind erfährt, wie es bei einer Übung steht.** An sein eigenes
  Benachrichtigungsziel gehen:
  - „Ada: Mathe-Woche hat begonnen“ mit Anzahl der Aufgaben und nötigen Richtigen,
  - „Ada: Mathe-Woche geschafft!“ mit „7 von 10 richtig“ und der Belohnung,
  - „Ada: Mathe-Woche nicht geschafft“ mit dem nächsten Anlauf („ab 15:30 Uhr“),
  - „Ada: Mathe-Woche abgelaufen“.
- **Die Eltern erfahren das Ergebnis** (geschafft, nicht geschafft, abgelaufen) als
  allgemeine Notiz ohne Namen, weil ein Benachrichtigungsdienst ein geteiltes Gerät
  sein kann. Die Einzelheiten zeigt die Elternkarte.
- **Neue Schalter** in den Einstellungen: „Benachrichtigung: Übung (Kind)“ und
  „(Elternteil)“, Standard an. Die Ruhezeiten gelten wie bei allen Benachrichtigungen.
- Alle Texte kommen in der Sprache von Home Assistant (Deutsch oder Englisch).

## Technisch

- `notify_exercises.py` baut die Notizen aus denselben Übergängen, aus denen
  `exercise_events.py` die Ereignisse feuert; Texte unter `exceptions.notify_exercise_*`.
- Matrix-Zeile `exercise` (`notify_exercise_child`, `notify_exercise_parent`).
  Bestehende Einträge bekommen die Schalter eingeschaltet.

## Update

Über den Marketplace aktualisieren und Home Assistant neu starten.

# Release v0.18.2 — Benachrichtigungen auf Deutsch

## Was sich ändert

- **Benachrichtigungen folgen der Sprache von Home Assistant.** Bisher kamen alle
  Hinweise, die LernTausch selbst verschickt, auf Englisch — auch wenn Home
  Assistant auf Deutsch eingestellt war. Das betrifft:
  - die Hinweise an das Kind („Ada: Aufgabe noch offen“, „Ada: keine Aufgabe offen“),
  - die Hinweise an die Eltern (Ergebnis eingetragen, Bestätigung nötig, Zeit
    abgelaufen, Kind gesperrt),
  - den Hinweis in der Seitenleiste („Es gibt Neuigkeiten beim Lernen“).

  Maßgeblich ist `Einstellungen > System > Allgemein > Sprache`. Unterstützt sind
  Deutsch und Englisch; regionale Varianten wie `de-CH` nutzen Deutsch, alle
  anderen Sprachen Englisch.
- Die Fälligkeit einer offenen Aufgabe steht als Uhrzeit (`16:30`) im Text statt als
  technischer Zeitstempel.
- Die ChoreOps-Anbindung meldet Entscheidungen auch ohne eingetragenen Approver, und
  eine geschenkte Belohnung wird direkt genehmigt (siehe `CHANGELOG.md`).

## Technisch

- Die Texte stehen in `translations/de.json` und `en.json` (Abschnitt `exceptions`,
  Schlüssel `notify_<art>_title`/`notify_<art>_message`) und werden über den
  Übersetzungslader von Home Assistant gelesen (`texts.py`). Neue Benachrichtigungen
  bekommen dort ihre Texte, nicht im Code.
- Hinweis: Fehlermeldungen von Aktionen und Panel sind noch Englisch.

## Update

Über den Marketplace aktualisieren und Home Assistant neu starten.

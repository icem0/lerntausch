# LernTausch v0.8.0

**Die Einstellungsseite hat jetzt Bereiche und eine eigene Aufgabenverwaltung.**

## Fehlerbehebung: alle Kinder werden angezeigt

Ein Kind, eine Aufgabe oder eine Regel, die unter „Konfigurieren“ neu
angelegt oder gelöscht wurde, kam erst nach einem Neustart von Home Assistant
im laufenden LernTausch an. Die Einstellungsseite und die Karten zeigten bis
dahin nur die Kinder vom letzten Start. Jetzt lädt sich der Eintrag nach dem
Anlegen oder Löschen sofort neu. Die Einstellungsseite liest die Daten außerdem
neu ein, wenn man von „Konfigurieren“ zurückkommt.

## Neu: Bereiche statt einer langen Seite

Die Seite hat oben Reiter: Übersicht, Kinder, Aufgaben, Regeln, Prämien,
ChoreOps und Elternteile. Die Übersicht zeigt pro Bereich die Anzahl der
Einträge. Der gewählte Reiter bleibt beim Neuladen erhalten.

## Neu: Aufgabenverwaltung für viele Aufgaben

Der Reiter „Aufgaben“ ist für hunderte Aufgaben gebaut:

- Suche über Frage, Id und Thema
- Filter nach Fach, Klasse, Art und Thema
- Gruppierung nach Fach, Klasse oder Art
- 25, 50 oder 100 Aufgaben pro Seite mit Blättern
- Spalte „Verwendet in“ zeigt, welche Regeln eine Aufgabe nutzen

## Update

Im Marketplace auf **0.8.0** aktualisieren und Home Assistant neu starten.
Gespeicherte Daten und Konfiguration bleiben unverändert.

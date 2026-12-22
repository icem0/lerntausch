# Release v0.34.0 -- Bedienung und Barrierefreiheit feiner

## Was sich ändert

- **Kinderkarte:** Textaufgaben öffnen die Texttastatur, Rechenaufgaben die
  Zifferntastatur. Das Urteil nach der Antwort steht direkt unter der Aufgabe.
  Abzeichen haben Namen für Screenreader. Ein überflüssiges „Keine offene
  Aufgabe." neben einem Zustand wie „Wartet auf Freigabe" oder „Alles
  erledigt" fällt weg.
- **Elternkarte:** „Alle freigeben" fragt mit der Zahl der wartenden
  Antworten nach, bevor alle auf einmal freigegeben werden. Die Wochenbalken
  werden für Screenreader zusammengefasst.
- **Panel:** Die Tab-Leiste ist mit Tastatur bedienbar (Pfeiltasten, Pos1,
  Ende) und korrekt mit der angezeigten Seite verbunden. KI-Generator, Tags
  und Aufgaben-Austausch klappen unter der Tabelle auf. „Neu laden" ist ein
  ruhiger Sekundärknopf, der Reset-Link ist rot markiert, die Tabs scrollen
  auf schmalen Bildschirmen statt umzubrechen, und auf Touch-Geräten sind
  kleine Tabellenknöpfe 44 px hoch.

## Was sich nicht ändert

Keine Befehle, Datenformate oder Rechte ändern sich. Bestehende Einträge,
Karten und Automationen bleiben unverändert gültig.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v0.34.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build`.
- Neue Frontend-Tests prüfen die Tastaturwahl der Kinderkarte, die Rückfrage
  beim Massen-Freigeben, die Screenreader-Namen und die Tastaturnavigation der
  Panel-Tabs.

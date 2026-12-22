# Release v1.2.2 — Direkt zu Kindern und Eltern

## Was sich ändert

- Die Seiten **Kinder** und **Elternteile** im LernTausch-Panel haben einen Knopf,
  der die Einstellungsseite von LernTausch in Home Assistant öffnet. Dort werden
  Kinder und Eltern angelegt, geändert und entfernt.
- Der Link oben auf der Seite heißt jetzt „Kinder und Eltern in den Einstellungen
  bearbeiten“. Vorher war nur vom Anlegen die Rede.

## Was du tun musst

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser neu
laden. Oben im Panel muss **v1.2.2** neben „LernTausch“ stehen.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Frontend-Build.

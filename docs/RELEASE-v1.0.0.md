# Release v1.0.0 -- LernTausch ist 1.0

## Was sich ändert

LernTausch erreicht **Version 1.0**. Die 1.0.0 gibt den Stand von v0.34.0 als
stabile Version frei -- inhaltlich ändert sich nichts.

Seit dem Start sind die zwei Dashboard-Karten für Kinder und Eltern, das
Konfigurationspanel mit Aufgaben, Übungen, Zuteilungen, Belohnungen und
ChoreOps-Anbindung, Benachrichtigungen sowie die bisherigen Migrationen
zusammengekommen. Ab 1.0 gelten die bestehenden Befehle, Daten- und
Exportformate als stabil.

## Was sich nicht ändert

Keine Befehle, Datenformate oder Rechte ändern sich. Bestehende Einträge,
Karten und Automationen bleiben unverändert gültig.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build`.

# Release v1.0.2 -- Kein überflüssiger Schalter mehr bei den Eltern

## Was sich ändert

Der überflüssige Schalter „Benachrichtigung ein/aus" bei den Elterneinstellungen
entfernt. Er hatte keine Bedeutung: ob ein Elternteil eine Benachrichtigung
bekommt, entscheidet allein das eingetragene Notify-Ziel.

Die Regel ist jetzt so einfach wie möglich:

* **Notify-Ziel eingetragen** → der Elternteil bekommt Benachrichtigungen auf
  diesem Dienst.
* **Kein Ziel eingetragen (Dropdown auf „kein Notify-Ziel")** → keine
  Benachrichtigung für diesen Elternteil.

Es gibt nichts mehr, was man versehentlich ausschalten könnte. Ein Elternteil
ohne Ziel bekommt einfach nichts – nicht über einen Schalter, nicht über einen
Fallback, nicht über einen gemeinsamen Dienst.

Was nicht geändert wird: die Benachrichtigungen gehen weiterhin nur an die
explizit eingestellten Ziele (Kind über sein Kind-Ziel, Eltern über ihre
eigenen Eltern-Ziele). Es gibt keinen Broadcast, keine Seitenleiste für alle
und keine Benachrichtigung an Konten, die keine Subentry konfiguriert haben.

## Was sich nicht ändert

Keine Befehle, Datenformate oder Rechte ändern sich. Bestehende Einträge,
Karten und Automationen bleiben unverändert gültig. Bestehende Eltern-Subentries
mit dem alten `notify_enabled`-Schalter werden beim Neuladen einfach den
Schalter ignorieren – entscheidend bleibt nur das eingetragene Ziel.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.2** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` – alles grün.

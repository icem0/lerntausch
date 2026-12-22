# Release v1.1.0 -- Die Benachrichtigungen liegen in einem Paket

## Was sich ändert

**Für dich ändert sich nichts im Verhalten.** Die Einstellungen bleiben, wo sie
sind:

- Das Notify-Ziel wählst du weiterhin beim Kind und beim Elternteil aus.
- Welche Ereignisse ein Kind oder ein Elternteil erfährt und in welchem
  Zeitraum keine Nachricht geht, stellst du weiterhin in den Einstellungen
  des Eintrags ein.
- Ohne eingetragenes Ziel wird keine Nachricht gesendet.

Im Hintergrund liegt der Code der Benachrichtigungen jetzt in einem Ordner
(`custom_components/lerntausch/notify/`). Dort gibt es genau eine Stelle, die
einen Notify-Dienst aufruft. Zwei automatische Prüfungen achten darauf, dass
das so bleibt: Sie melden einen Fehler, wenn ein anderes Modul einen
Notify-Dienst aufruft oder direkt in die Seitenleiste von Home Assistant
schreibt.

Die Funktion zum Entfernen alter Notizen beim Start aus v1.0.7 ist weiterhin
enthalten.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.1.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` -- alles grün.
- Alle bisherigen Tests bleiben unverändert erhalten.
- Zwei neue Prüfungen: `test_only_the_delivery_module_calls_a_notify_service`
  und `test_no_module_writes_into_the_sidebar_store_itself`.

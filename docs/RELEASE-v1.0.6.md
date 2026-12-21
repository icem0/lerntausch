# Release v1.0.6 -- Der Schutz ist jetzt strukturell

## Was sich ändert

**Kein Verhalten ändert sich** -- v1.0.5 hat den geteilten Store bereits
ausgesperrt. v1.0.6 macht den Schutz *strukturell*: es gibt jetzt **einen**
einzigen Helfer (`call_notify_service` in `notify_helper.py`), über den
jegliche Zustellung läuft. Er weist einen geteilten Dienst als letztes Wort
zurück. Kein künftiger Pfad kann den Schutz vergessen.

Zusätzlich pinnen zwei neue Tests die Garantie:

* `test_the_startup_notifies_nobody_but_the_configured_targets` -- der
  gemeldete Fall: beim Start von Home Assistant bekommt nur das eigene
  Ziel des Kindes eine Nachricht, und der gemeinsame Store bleibt leer.
* `test_only_the_configured_targets_are_called` -- kein Notify-Dienst
  wird je gerufen, den die Subentries nicht nennen.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.6** muss oben neben „LernTausch" im Panel stehen.

Falls bei dir ein Reparaturhinweis `notify_target_shared_service` steht,
hat ein Kind oder ein Elternteil einen geteilten Dienst als Notify-Ziel --
bitte das eigene Ziel eintragen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` -- alles grün.
- Zwei neue Regressionstests, die den Schutz in beiden Formen (mit und ohne
  Präfix) und über den gesamten Pfad (Kind, Elternteil, Übung, Reparaturhinweis)
  pinnen.

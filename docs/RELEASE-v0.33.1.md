# Release v0.33.1 -- Doppeltes Notify-Ziel blockiert den Eintrag nicht mehr

## Was sich ändert

Seit v0.32.0 darf ein Notify-Ziel nur einem Kind gehören. Hatten bereits zwei
Kinder dasselbe Ziel gespeichert (zum Beispiel beide das alte Ziel `notify`),
scheiterte beim Laden mit einem `ValueError: child subentry: notify target
'notify' already used by child ...` -- der komplette Eintrag von LernTausch
war nicht mehr nutzbar.

Jetzt gilt:

- Der Eintrag **lädt wieder**, auch wenn ein Ziel doppelt vergeben ist.
- Das Ziel bleibt beim **ersten Kind** in Subentry-Reihenfolge; die weiteren
  Kinder bekommen keine Notiz dorthin. Ein Gerät empfängt so nie die Notizen
  zweier Kinder.
- Ein **Reparaturhinweis** (`child_notify_target_shared`) nennt das geteilte
  Ziel und seine Kinder, damit die Konfiguration bereinigt werden kann.
- Das **Kind-Formular** lehnt ein bereits von einem anderen Kind verwendetes
  Ziel mit dem Formfehler `notify_target_taken` ab. Bestehende Duplikate
  bleiben bearbeitbar, damit das zweite Kind das Ziel leeren kann.

## Was sich nicht ändert

Die Meldungen an die Kinder gehen weiterhin nur an das Ziel des jeweiligen
Kindes. Ein Kind ohne Ziel bekommt keine Meldung; geteilte Dienste wie
`persistent_notification` bleiben für Kinder gesperrt (§13.4).

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v0.33.1** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `tests/ha/test_notify_target_conflict.py` pinnt, dass ein Eintrag mit zwei
  Kindern und demselben Ziel wieder lädt, der Konflikt gemeldet wird und das
  geteilte Ziel nur die Notiz des ersten Kindes erhält.
- `tests/ha/test_child_flow.py` pinnt, dass das Formular ein vergebenes Ziel
  beim Hinzufügen und Bearbeiten ablehnt und bestehende Duplikate bearbeitbar
  bleiben.

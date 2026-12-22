# Release v1.0.7 -- Der Start räumt auf

## Was sich ändert

**Kein neues Verhalten bei der Zustellung.** Die Prüfung bleibt wie in v1.0.6:
Eine Benachrichtigung geht nur an die Ziele, die die Subentries des Kindes und der
Eltern benennen. Der geteilte Store (`persistent_notification`) erreicht nie eine
Nachricht von LernTausch. **Lieber gar keine Nachricht als eine an alle.**

**Neu: Der Start entfernt alte Notizen.** Versionen bis v0.30 haben ihre
Sidebar-Notizen direkt in den gemeinsamen Store von Home Assistant geschrieben.
Dort werden sie gespeichert und bei jedem Neustart von jedem Konto eingelesen.
Das blieb seit dem Schutz von v1.0.5/v1.0.6 stehen -- eine alte Notiz erschien
nach jedem Neustart, obwohl seit dem Update nichts mehr gesendet wurde.

v1.0.7 entfernt beim Einrichten eines Eintrags die alten Notizen von
LernTausch aus dem Store, anhand der Kennung, die die alten Versionen
vergeben haben (`lerntausch_<Eintrag>_<Art>`). Notizen anderer Integrationen
bleiben unberührt.

## Update

Update über den Marketplace, Home Assistant neu starten. **v1.0.7** muss oben
neben „LernTausch" im Panel stehen.

Older sidebar notes of LernTausch disappear after the first start. If you see a
custom note of another integration, that is not from LernTausch.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` -- alles grün.
- Neuer Test `test_no_target_no_notification_at_all`: ohne Ziel wird kein
  einziges Notify aufgerufen.
- Neuer Test `test_the_start_removes_the_notes_old_versions_left_behind`: alte
  Notizen im Store werden beim Start entfernt, Notizen anderer Integrationen
  bleiben.

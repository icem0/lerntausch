# Release v1.1.2 -- Alte Eltern-Einträge bleiben erhalten

## Was falsch war

Version v1.0.2 hat den überflüssigen Schalter `notify_enabled` bei den
Elternteilen entfernt und in den Release-Notizen angekündigt, bestehende
Eltern-Subentries würden ihn beim Neuladen einfach ignorieren. Das stimmte
nicht: Die Prüfung der Subentries lehnte unbekannte Schlüssel ab. Ein
Elternteil, dessen Eintrag noch aus einer älteren Version stammte, wurde
deshalb beim Start als unlesbar verworfen. Er verlor seine Elternrolle und
bekam auch mit eingetragenem Notify-Ziel keine Nachricht mehr.

## Was sich ändert

Der alte Schlüssel `notify_enabled` wird beim Lesen eines bestehenden
Eltern-Subentries jetzt gelesen und ignoriert, statt den ganzen Eintrag zu
verwerfen.

- **Alte Eltern-Subentries bleiben erhalten:** Konto, Elternrolle und
  Notify-Ziel werden wieder übernommen.
- **Neu gespeichert wird der alte Schlüssel nicht mehr:** Wer den Elternteil
  im Formular bearbeitet und speichert, hat danach einen sauberen Eintrag.
- **Entscheidend bleibt allein das Notify-Ziel:** Steht dort „Kein
  Notify-Ziel", bekommt der Elternteil keine Nachricht. Steht dort ein Dienst,
  gehen die Notizen nur an diesen Dienst. Ein geteilter Dienst wie
  `notify.persistent_notification` bleibt ausgeschlossen und wird als
  geteilter Dienst gemeldet, auch wenn er auf einem direkt gebauten oder
  älteren Weg in die Konfiguration gelangt.

## Was sich nicht ändert

Keine Befehle, Datenformate oder Rechte ändern sich. Bestehende Einträge,
Karten und Automationen bleiben gültig. Die Regel für das Senden bleibt:
Notizen gehen nur an Ziele, die auf einem Kind- oder Eltern-Subentry
eingetragen sind; ohne Ziel wird nichts gesendet.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.1.2** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` -- alles grün.
- Neue Tests: Ein alter Eltern-Subentry mit `notify_enabled` bleibt lesbar
  und nur der Elternteil mit Notify-Ziel bekommt eine Nachricht; ein
  direkt gebautes Eltern-Ziel `notify.persistent_notification` wird auch in
  den Eltern-Ziel-Funktionen abgewiesen und gemeldet.

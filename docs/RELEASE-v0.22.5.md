# Release v0.22.5 -- Jedes Elternkonto darf freigeben

## Was sich ändert

- **Das Genehmiger-Feld ist weg.** In den Optionen gibt es kein Feld
  „Elternkonten (auswählen)“ mehr, und das Panel zeigt keinen Abschnitt
  „Freigabeberechtigte Konten“ mehr an.
- **Jedes eingetragene Elternkonto darf bestätigen.** Die Elternrechte werden
  aus den `parent`-Subentries abgeleitet: Wer als Elternteil angelegt ist,
  bekommt die Elternrechte und darf freigeben — auch ohne Administratorrechte.
  Administratorkonten bleiben Eltern.
- **Alte Einträge laden weiter.** Ein gespeicherter `approvers`-Schlüssel in
  den Optionen wird sicher gelesen und verworfen; beim nächsten Speichern der
  Optionen wird er nicht mehr geschrieben.
- **ChoreOps unverändert:** Die Legacy-Schlüssel `approver_name` und
  `parent_approvers` in ChoreOps-Zuordnungen werden weiterhin gelesen und
  verworfen.

## Aktualisieren

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Oben im Panel muss **v0.22.5** neben „LernTausch“ stehen.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `tsc`, `vitest`, Frontend-Build und
  `scripts/check_version.py`.

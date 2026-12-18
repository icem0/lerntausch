# Release v0.22.1 — Zuteilungsnote speichert, Standard 3

## Was sich ändert

- **Die Mindestnote einer Zuteilung lässt sich jetzt speichern.** Wer unter
  „Zuteilungen“ die Note in „Bestanden ab Note“ geändert und gespeichert hat,
  bekam beim nächsten Öffnen wieder die alte Note. Die Auswahl wurde nicht in
  das Formular übernommen, sodass beim Speichern der alte Wert gesendet wurde.
  Jetzt bleibt die geänderte Note gespeichert.
- **Neue Zuteilungen starten mit Note 3.** Der Standard für „Bestanden ab
  Note“ ist jetzt 3 statt 4 — im Panel und im Backend gleich.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch“ oben muss **v0.22.1** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Build des
  Frontend-Moduls.
- Neue Zuteilung hat Note 3 vorausgewählt; eine änderte Note wird beim
  Speichern als `pass_grade` an `lerntausch/save_assignment` geschickt.
- `normalise_assignment_data` setzt ohne Angabe `pass_grade` auf 3.

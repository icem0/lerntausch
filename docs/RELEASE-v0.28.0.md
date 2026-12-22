# Release v0.28.0 -- der Übungs-Filter greift besser: Klasse, Schulart, Fach, Tags

## Was sich ändert

Beim Anlegen einer Übung (Übungen im Config-Panel) lässt sich der Filter, der
auswählt, welche Aufgaben ein Kind bekommt, jetzt über **Dropdowns** wählen statt
über freie Texteingaben:

- **Klasse** – die Klassen, die unter den konfigurierten Aufgaben vorkommen, als
  Auswahl (statt eines freien Textfelds).
- **Schulart** – neu: Grundschule, Mittelschule, Realschule oder Gymnasium. Eine
  Übung lässt sich so auf die Aufgaben einer Schulart einschränken; das Backend
  wertet `filter_school_type` aus, wenn eine Runde Aufgaben zieht.
- **Fach** – wie gehabt als Auswahl (Mathematik, Deutsch …).
- **Tags** – die vorhandenen Themen als auswählbare Markierungen (statt eines
  kommaseparierten Textfelds).
- **Sprache** und die **Task-Sätze** bleiben Auswahl bzw. Markierungen.

Leer gelassene Felder schränken nichts ein. Wer eine Übung auf Mathematik für
Klasse 3 am Gymnasium festlegt, bekommt genau die Aufgaben, die all das tragen.
Eine Übung mit fester Aufgabenliste ignoriert den Filter wie bisher.

Die Karten, das Dashboard und die Aufgaben-Seiten sind unverändert.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu laden.
**v0.28.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `tests/logic/test_exercise_candidates.py` pinnt Fach, Klasse, Schulart, Tags und
  Task-Sätze als Filter, die leeren Filter und die feste Aufgabenliste.
- Das Panel testet das neue Formular (Klasse als Auswahl, Schulart, Tags als
  Markierungen) und dass die gespeicherte Übung den Schularten-Filter trägt.

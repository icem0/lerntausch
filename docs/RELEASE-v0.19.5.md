# Release v0.19.5 — „unknown tasks“ beim Speichern einer Übung, die echte Ursache

## Was war los

Das Speichern der Übung „Brüche und Einheiten“ (Filter: Mathematik) wurde auch
mit v0.19.3 und v0.19.4 abgelehnt:

```
exercise: unknown tasks ['ki-math-261214205525-n01', ...] or children []
```

Die neun KI-Aufgaben kamen nicht aus der Auswahl der Seite, sondern aus der
Übung selbst:

1. Die Übung hatte früher feste Aufgaben (diese KI-Aufgaben) und wurde dann auf
   den Filter umgestellt.
2. Beim Umschalten leerte das Formular die Aufgabenliste nicht, und das Backend
   speicherte sie mit. Die Übung trug sie seitdem unsichtbar.
3. Die KI-Aufgaben wurden später gelöscht. Die Bereinigung aus v0.19.3 fasst
   nur Übungen mit **festen** Aufgaben an, diese Filter-Übung blieb, wie sie war.
4. Jedes Speichern schickte die versteckte Liste mit, und das Backend prüfte sie,
   obwohl die Übung sie gar nicht nutzt.

v0.19.3 und v0.19.4 haben die Prüfung der **gewählten** Aufgaben verbessert;
die versteckte Liste haben beide nicht erfasst.

## Was jetzt anders ist

- Eine Filter-Übung hat keine Aufgabenliste: Das Backend verwirft sie beim
  Speichern und beim Laden (`logic/exercises.normalise_exercise_data`). Eine
  bestehende Übung wird dadurch ohne Zutun bereinigt.
- Die Seite schickt die Aufgabenliste nur bei festen Aufgaben mit.

## Tests

- `tests/ha/test_exercise_admin.py::test_a_filter_exercise_carries_no_hidden_tasks`
  stellt den Fall nach (Filter-Übung mit zwei gelöschten KI-Aufgaben, Dokument
  lesen, unverändert speichern) und schlägt auf v0.19.4 mit genau der Meldung fehl.
- `frontend/src/panel-exercises.test.ts`: Eine Filter-Übung schickt keine Aufgaben.

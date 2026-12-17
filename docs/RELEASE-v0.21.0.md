# Release v0.21.0 — Zuteilungen und Noten

## Was sich ändert

Eine **Übung** sagt jetzt nur noch, **welche Aufgaben** dein Kind bekommt und
**wie viele**. Wer die Übung bekommt, wie lange, wofür und ab welcher Note sie
bestanden ist, steht in einer eigenen **Zuteilung**. Dazu kommt die **Note**
1 bis 6, die jede abgeschlossene Runne bekommt.

- **Neue Seite „Zuteilungen“.** Neben „Übungen“ gibt es jetzt „Zuteilungen“:
  dort legst du zu einer Übung das Kind, den Zeitraum („Ab“/„Bis“), die
  Belohnung und die **Mindestnote** fest, ab der die Übung bestanden ist
  (1 = beste Note, 6 = schlechteste). Eine Belohnung, die es noch nicht gibt,
  wird dabei angelegt. Ohne Zuteilung bekommt ein Kind keine Übung.
- **Noten von 1 bis 6.** Am Ende jeder Runde steht eine Note: 90 % richtig
  oder mehr ist 1, 70 % ist 2, 50 % ist 3, 40 % ist 4, 20 % ist 5, alles
  andere 6. Bestanden ist, wenn die Note gleich oder besser ist als die
  Mindestnote der Zuteilung — dann gibt es die Belohnung (mit ChoreOps
  gebucht). Abgelaufene Aufgaben zählen nicht als falsch und kommen später
  noch einmal; nur beantwortete Aufgaben zählen in den Anteil.
- **Aufgaben werden live gezogen.** Die nächste Aufgabe der Runde kommt erst
  dann aus dem Pool, wenn das Kind sie braucht — nie zweimal in derselben
  Runde.
- **Die Fach-Note auf der Karte.** Die Karte des Kindes zeigt die Noten je
  Fach: der Durchschnitt der letzten abgeschlossenen Übungssätze. Wird eine
  Note besser, leuchtet das Fach auf. Wie viele Läufe einfließen, steht in den
  **Optionen** des Eintrags (Standard: die letzten 10; ein leeres Feld heißt:
  alle). Ohne abgeschlossene Runde gibt es keine Note.
- **Alte Übungen werden umgestellt.** Beim Update werden die alten Felder
  („davon richtig“, „Belohnung“, „für alle Kinder / einzelne“, „Ab / Bis“)
  gelesen und in Zuteilungen umgewandelt; die Übung selbst trägt sie nicht
  mehr.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch“ oben muss **v0.21.0** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Build des
  Frontend-Moduls.
- Legacy-Übungen mit `required`, `reward`, `all_children`, `child_ids`,
  `start_date` und `end_date` laden ohne Fehler; die Felder werden beim
  Speichern entfernt und in Zuteilungen umgewandelt.
- Eine Runne ohne Zuteilung startet nicht; eine abgelaufene Aufgabe zählt
  nicht als falsch und kommt in derselben Runde wieder.

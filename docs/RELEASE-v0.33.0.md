# Release v0.33.0 -- Aktive Zuteilungen liefern ihre Aufgabe automatisch

## Was sich ändert

Eine **Zuteilung** in LernTausch verbindet eine Übung mit einem Kind und einem
Datumsfenster. Bisher entstand dadurch zwar ein Lauf, die Kinderkarte blieb
aber leer: Die erste konkrete Aufgabe wurde nur geöffnet, wenn ein Elternteil
manuell eine Aufgabe anbot -- obwohl die Zuteilung längst aktiv war.

Jetzt öffnet LernTausch die fällige Aufgabe selbstständig:

- beim Laden des Eintrags und beim Speichern einer Zuteilung,
- nach einer beantworteten, freigegebenen oder abgelehnten Aufgabe,
- wenn die Kinderkarte gelesen wird (Sicherheitsnetz),
- über den Weck-Timer am Beginn und Ende eines Zuteilungsfensters, am Ende
  einer Wartezeit nach einem Fehlversuch und an Periodengrenzen
  (täglich/wöchentlich/monatlich).

Dabei gelten die bisherigen Regeln: Gesperrte Kinder und Aufgaben, die auf eine
Elterliche Freigabe warten, bekommen keine neue Aufgabe; Geschwisterkinder
ohne Zuteilung erhalten nichts von der Aufgabe des anderen Kindes. Ohne
Zuteilung entstehen weiterhin keine freien Aufgaben -- alte Einträge ohne
Zuteilungen verhalten sich wie bisher.

Es gibt keinen zusätzlichen Knopf: Die Aufgabe kommt ohne Aktion von
Elternteil oder Kind auf der Kinderkarte an.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v0.33.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `tests/ha/test_auto_offer.py` pinnt, dass eine aktive Zuteilung ohne
  Eltern-Button eine Aufgabe auf der Kinderkarte zeigt, Fenster außerhalb und
  deaktivierte Zuteilungen leer bleiben, Geschwister nichts sehen, die nächste
  Aufgabe nach Antwort und Freigabe erscheint und der Weck-Timer den Beginn
  des Zuteilungsfensters auslöst.
- `tests/test_line_budget.py` und `scripts/check_version.py` prüfen Budget und
  alle Versionsmarker.

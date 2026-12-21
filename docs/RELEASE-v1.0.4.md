# Release v1.0.4 -- Zwei Reihenfolgen und ein Filter

## Was sich ändert

Der zweite Teil des Scans (diesmal durch die HA-Schicht und die Karten) hat
drei Dinge gefunden, die nicht ganz in der Reihenfolge passierten, in der sie
passieren sollten.

### 1. Eine Belohnungsanfrage war zu spät notiert

Wenn ein Elternteil eine Belohnung anfragt (`lerntausch.request_reward`),
legt LernTausch dem Kind die Aufgabe des Privilegs vor. Diese Anfrage wird
notiert -- mit dem Grund, den der Elternteil getippt hat, und der Quelle, aus
der sie kam. Die Entscheidung über die Antwort liest diese Notiz und nimmt
sie weg; die Ereignisse `lerntausch_reward_granted` und
`lerntausch_reward_denied` tragen sie weiter.

Die Notiz stand bisher **nach** dem Zustand: der Zustand wurde zuerst
veröffentlicht (die Aufgabe stand auf der Karte des Kindes), und erst danach
wurde die Anfrage notiert. Wer in diesem Moment antwortete -- das Kind kann
das sofort --, fand keine Anfrage: die Ereignisse der Belohnung blieben aus,
und eine Automatisierung, die darauf wartet, lief nie.

Die Anfrage wird jetzt **vor** dem Zustand notiert. Damit findet jede
Entscheidung sie, auch die, die im selben Moment kommt.

### 2. Die Reparaturhinweise kamen nach dem Zustand

Der Kommentar im Coordinator sagt seit langem: „Die Hinweise werden *vor* dem
Zustand geschrieben, damit ein Zuhörer des Push-Naht beide Hälften eines
Übergangs sieht." Der Code machte das Gegenteil: der Zustand wurde zuerst
veröffentlicht, die Hinweise danach. Die zweite Zuweisung, die das täuschen
sollte, tat nichts, denn der Zustand war derselbe.

Jetzt ist es wie der Kommentar sagt: die Hinweise stehen da, wenn der Zustand
gemeldet wird. Wer die Reparaturhinweise liest (die WebSocket-Ansichten, die
Panel-Seiten), sieht sie damit ohnehin wie bisher -- nur der Übergang selbst
ist jetzt richtig.

### 3. Der Sprachfilter kennt „Ohne Sprache"

Der Sprachfilter der Aufgaben kannte den Fall „Aufgabe ohne Sprache" bereits
im Code, und der Text „Ohne Sprache" lag in den Übersetzungen -- angeboten
wurde er nie. In einer gemischten Liste (Rechenaufgaben und Vokabelaufgaben)
konnte man die Aufgaben ohne Sprache also nicht herausfiltern. Das Dropdown
der Sprachen bietet die Option jetzt an, wenn es Sprachen gibt und es auch
Aufgaben ohne Sprache gibt. Wer nur Rechenaufgaben hat, bekommt das Dropdown
weiterhin nicht zu sehen.

## Was sich nicht ändert

Keine Befehle, Datenformate, Karten oder Rechte ändern sich. Bestehende
Einträge, Karten und Automationen bleiben unverändert gültig. Die Ereignisse
der Belohnung tragen wie bisher nur die Griffe (Aufgabe, Kind, Privileg,
Quelle, Grund) -- niemals eine Antwort.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.4** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` – alles grün.
- Neue Regressionstests: die Belohnungsanfrage vor der Meldung des Zustands,
  die Reparaturhinweise vor der Meldung des Zustands und der Filter „Ohne
  Sprache".

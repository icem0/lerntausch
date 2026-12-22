# Release v0.32.0 -- Benachrichtigungen bleiben bei der richtigen Person

## Was sich ändert

Zwei Fehler führten dazu, dass Meldungen auch bei denen ankamen, die nichts mit dem Kind zu tun haben:

**Die Nachbarin (Fehler 1)** bekommt Benachrichtigungen, obwohl sie in LernTausch gar nicht registriert ist. Ursache: Ein Elternteil konnte `persistent_notification` als eigenes Notify-Ziel eintragen. Core zeigt den generischen Hinweis in der Seitenleiste **jedem** Konto an -- `persistent_notification/subscribe` hat keinen Admin-Schutz. Also las dort auch die Nachbarin den Hinweis.

Der Eltern-Pfad blockiert jetzt geteilte Dienste (`persistent_notification`, `send_message`) wie schon der Kind-Pfad (`logic/parents.py::parent_receives_notes`). Ein Elternteil ohne eigenes, echtes Ziel bekommt keine Meldung -- und die Nachbarin auch nicht.

**Kind „AIBCXY" bekommt Meldungen für jedes Kind (Fehler 2)** ohne offene Aufgabe. Ursache: Dasselbe Notify-Ziel durfte mehreren Kindern gleichzeitig gehören. Säßen drei Kinder auf demselben Tablet-Ziel, sah das Tablet die Meldung jedes Kindes -- nicht nur die des eigenen.

Der Eintrag lädt jetzt nicht mehr, wenn ein Ziel doppelt vergeben ist
(`coordinator_config.py::configured_children` lehnt ein Duplikat ab). Ein
Notify-Ziel gehört ab sofort genau einem Kind.

## Was sich nicht ändert

Die Meldungen an die **Kinder** gehen wie bisher an das Ziel des jeweiligen Kindes
und nur, wenn es das Kind betrifft. Ein Kind ohne Ziel bekommt keine Meldung --
das ist der sichere Standard (§13.4).

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v0.32.0** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `tests/logic/test_parents.py` pinnt, dass ein Elternteil mit
  `persistent_notification` als Ziel nicht mehr als erreichbar gilt.
- `tests/logic/test_children.py` und `tests/test_line_budget.py` pinnt das
  400-Zeilen-Budget der geänderten Module.
- `tests/ha/test_notifications.py` pinnt, dass ein Elternteil mit eigenem Ziel
  auf seinem Gerät benachrichtigt wird und kein generischer Hinweis für den
  ganzen Haushalt entsteht.
- Ein manueller Test mit drei Kindern und einem gemeinsamen Ziel zeigt vor dem
  Fix drei Meldungen auf dem Gerät, nach dem Fix wird der Eintrag abgelehnt.

# LernTausch v0.9.0

**Fristen mit Zeitzone, Ablauf und Sperr-Ende kommen von selbst an, Tests gegen ein echtes Home Assistant.**

## Verbesserungen

* **Zeitzone (AP67).** Die Uhr der Integration ist jetzt die von Home Assistant, in der dort
  eingestellten Zeitzone und mit Offset (z. B. `2026-12-14T16:00:00+01:00`). Vorher war es
  die Systemzeit des Containers ohne Zeitzone, oft UTC; bei der Zeitumstellung verschoben
  sich Fristen und Sperren um eine Stunde. Alte gespeicherte Zeitstempel ohne Zeitzone
  werden als Ortszeit gelesen, es geht nichts verloren.
* **Ablauf und Sperr-Ende werden gepusht (AP66).** Bisher blieb eine abgelaufene Aufgabe oder
  eine beendete Sperre im Status-Sensor stehen, bis zufällig etwas anderes passierte.
  Jetzt plant die Integration einen Timer auf die nächste Frist bzw. das Sperr-Ende;
  `phase`, `locked` und `expired` ändern sich pünktlich, Automationen darauf feuern.
* **Tests gegen ein echtes Home Assistant (AP68).** Ein neuer Test richtet in der CI einen
  ganzen Eintrag auf echtem Home Assistant ein: Dialog, zweiter Eintrag wird abgewiesen,
  Kind-Untereintrag mit Entitäten, Rechteprüfung an Regler und Knopf, Zeitzone, Timer und
  Entladen. Geprüft mit Home Assistant **2026.11.0** und **2026.12.2**.

## Fehlerbehebung

* Das Entladen des Eintrags scheiterte, wenn das Frontend nicht geladen war (`KeyError`).

## Update

Über den Marketplace auf v0.9.0 aktualisieren und Home Assistant neu starten.

# Release v0.33.2 -- Abgelaufene Aufgaben werden auch ohne Zuteilung verbucht

## Was sich ändert

Der Weck-Timer und der Dashboard-Abruf rufen `offer_due_tasks` auf. Das kehrte
bei Einträgen ohne Zuteilungen bisher sofort zurück -- noch bevor
`advance_expiry` und `sync_runs` liefen. Eine offene Challenge, die ohne
Zuteilung angeboten wurde (etwa über `lerntausch_offer_challenge`), blieb
dadurch nach ihrem Ablauf im Zustand offen; die automatische
Verpasst-Markierung wurde weder beim Timer noch beim Öffnen der Karte
gespeichert.

Jetzt gilt:

- Ablauf und offene Übungsläufe werden **immer zuerst** verbucht, auch ohne
  Zuteilungen.
- Das Öffnen neuer Aufgaben bleibt ohne Zuteilung weiterhin aus -- es gibt
  keine freien Aufgaben.
- Der Status-Sensor meldet `expired` weiterhin pünktlich, und die Kinderkarte
  zeigt den abgelaufenen Zustand statt „Alles erledigt".

## Was sich nicht ändert

Aktive Zuteilungen öffnen weiterhin automatisch die nächste Aufgabe. Rechte,
Benachrichtigungen und Belohnungen bleiben unverändert.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v0.33.2** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, der Frontend-Build und
  `scripts/check_version.py`.
- `tests/ha/test_auto_offer.py` pinnt, dass eine abgelaufene Challenge ohne
  Zuteilung beim Dashboard-Abruf als verpasst gespeichert und nicht mehr
  angeboten wird.
- `tests/ha/test_wakeup_timer.py` pinnt, dass der Status-Sensor am Ablauf
  weiterhin `expired` meldet.

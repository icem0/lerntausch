# Release v1.1.1 -- Das Auswahl-Feld zeigt das gespeicherte Ziel

## Was falsch war

Das Feld „Notify-Ziel" im Formular eines Kindes oder Elternteils hat ein
gespeichertes Ziel in zwei Fällen nicht richtig angezeigt:

- **Ziel mit Zusatz `notify.`:** War zum Beispiel `notify.mobile_app_ada`
  gespeichert, erschien das Feld als wäre nichts ausgewählt. Die Auswahl
  bietet den Dienst aber nur als `mobile_app_ada` an. LernTausch hat
  trotzdem an diesen Dienst gesendet.
- **Kein Ziel beim Elternteil:** Das Feld erschien leer statt „Kein
  Notify-Ziel".

## Was sich ändert

Das Feld zeigt jetzt genau das Ziel, das LernTausch verwendet. Das gilt für
Kinder und Eltern.

- Steht dort „Kein Notify-Ziel", sendet LernTausch an diese Person nichts.
- Steht dort ein Dienst, geht die Nachricht an diesen Dienst. Wähle „Kein
  Notify-Ziel", damit nichts mehr gesendet wird.

Die gespeicherten Ziele selbst werden durch das Update nicht verändert. Auch
die Regeln für das Senden bleiben unverändert: kein Ziel, keine Nachricht.

## Was du prüfen kannst

Öffne für jedes Kind und jeden Elternteil das Formular: Einstellungen →
Geräte und Dienste → LernTausch → den Eintrag anklicken. Sieh dir an, was im
Feld „Notify-Ziel" steht.

Warum eine Nachricht kam, lässt sich an diesem Feld jetzt ablesen.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.1.1** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` -- alles grün.
- Drei neue Tests: Das Feld zeigt ein gespeichertes Ziel mit und ohne Zusatz
  `notify.` als ausgewählt, und ohne Ziel „Kein Notify-Ziel".

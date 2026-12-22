# Release v1.1.3 -- Nie wieder `notify.notify` an alle Geräte

## Was falsch war

Home Assistant registriert mit der Mobile-App einen **allgemeinen** Dienst
`notify.notify`. Wird dieser Dienst ohne eigenes Ziel aufgerufen, schickt Home
Assistant die Nachricht an **alle** angemeldeten Push-Geräte -- also an jedes
Konto, das die App verbunden hat.

Dieser Dienst stand im Auswahlfeld „Notify-Ziel" zur Auswahl. Wählte jemand
`notify.notify` (oder stand dieser Wert schon in einem alten Kind- oder
Eltern-Subentry), hat LernTausch genau diesen Dienst aufgerufen. Die Nachricht
ging damit an alle Geräte statt nur an das eingestellte Ziel.

## Was sich ändert

Der allgemeine Dienst `notify` gilt jetzt überall als gesperrt -- wie der
geteilte Seitenleisten-Dienst `persistent_notification`:

- **Nicht mehr im Auswahlfeld:** `notify.notify` wird bei Kind und Elternteil
  nicht mehr angeboten. Zur Auswahl stehen nur noch gerätespezifische Dienste
  (zum Beispiel `notify.mobile_app_iphone_x`).
- **Abgelehnt im Formular:** Wer `notify` oder `notify.notify` einsendet,
  bekommt den Formularfehler „Dieses Benachrichtigungsziel ist nicht erlaubt".
- **Alte Einträge senden nicht mehr:** Steht in einem bestehenden Subentry noch
  `notify` oder `notify.notify`, wird das Ziel als geteilter Dienst gemeldet
  (`notify_target_shared_service: notify`) und im Formular als „Kein
  Notify-Ziel" angezeigt. Es wird nichts dorthin gesendet.
- **Letzte Sicherung in der Zustellung:** Auch für Kinder, Eltern und
  Übungsnotizen prüft die Zustellung den Zielnamen normalisiert; `notify` wird
  verworfen, bevor irgendein Notify-Dienst aufgerufen wird.

## Was sich nicht ändert

Die Regel bleibt: **Ohne Ziel wird nichts gesendet.** Ein eingetragenes,
gerätespezifisches Ziel wie `notify.mobile_app_iphone_von_matthias` bekommt
weiterhin genau die Notizen, die für dieses Kind oder diesen Elternteil
bestimmt sind. Andere Konten und Geräte bekommen nichts. Keine Befehle,
Datenformate oder Rechte ändern sich.

**Hinweis für bestehende Einträge:** Falls im Feld „Notify-Ziel" bisher
`notify.notify` stand, bitte das Formular öffnen und das eigene Gerät (z. B.
`notify.mobile_app_...`) auswählen. Bis dahin wird für dieses Kind bzw. diesen
Elternteil nichts gesendet -- lieber gar keine Nachricht als eine an alle.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.1.3** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` -- alles grün.
- Neue Tests: `notify.notify`/`notify` wird im Kind- und Elternformular
  abgelehnt, aus den Auswahloptionen entfernt und aus gespeicherten Zielen als
  „kein Ziel" gelesen; die Zustellung für Kinder, Eltern und Übungen ruft den
  allgemeinen Dienst nie auf und meldet ein solches Alt-Ziel; ein
  gerätespezifisches Ziel erhält weiterhin seine Notizen.

# Release v1.0.1 -- Benachrichtigungen nur noch bei den Richtigen

## Was sich ändert

LernTausch benachrichtigt ab jetzt **nur noch die explizit eingestellten Ziele**
– und sonst niemanden. Die Bereinigung betrifft drei Stellen:

1. **Keine Seitenleiste mehr für alle.** Bislang wurde ein generischer Hinweis
   als ``persistent_notification`` in die Seitenleiste geschrieben, sobald kein
   Elternteil ein eigenes Notify-Ziel hatte. Core zeigt solche Hinweise in der
   Seitenleiste **jedes** Kontos an – auch Kinder und unbeteiligte User. Dieser
   Fallback entfällt komplett: lieber gar keine Nachricht als eine an alle.

2. **Nur eigene Ziele.** Ein Kind bekommt seine Aufgaben- und Übungs-Notes nur
   über den unter den Kindereinstellungen eingestellten Notify-Dienst. Ohne
   Ziel keine Note. Ein Elternteil bekommt Eltern-Notes nur über sein eigenes
   eingestelltes Ziel. Ohne Ziel keine Note.

3. **Kein Broadcast mehr.** Die Notify-Dienste des Hauses wurden nie als
   Fallback verwendet – das bleibt so. Ein Dienst, den keine Subentry nennt,
   wird nie angerufen. Ein Konto, das keine Subentry konfiguriert, wird nie
   benachrichtigt.

Was nicht geändert wird: die Matrix der **Q15** und die Ruhefenster entscheiden
weiterhin, ob eine Note rausgeht – und die Eltern-News bleiben generisch, ohne
Kind, Ergebnis oder Versuchszahl, damit ein gemeinsames Gerät keine
Personendaten liest.

## Was sich nicht ändert

Keine Befehle, Datenformate oder Rechte ändern sich. Bestehende Einträge,
Karten und Automationen bleiben unverändert gültig. Die Notify-Auswahl im
Kind- und Elternformular bleibt ein Dropdown der real registrierten Dienste;
``persistent_notification`` und ``send_message`` sind weiterhin nicht auswählbar.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.1** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` – alles grün.

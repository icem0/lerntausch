# LernTausch v0.13.0

**Die Elternkarte zeigt eine Statistik (AP20).**

## Neu

* **Statistik in der Elternkarte.** Im Editor der Karte gibt es den Schalter „Statistik
  anzeigen“ (`show_statistics`, Vorgabe aus). Eingeschaltet zeigt die Karte eines
  Elternteils eine Tabelle mit einer Zeile je Kind:
  * **Heute**, **7 Tage**, **Gesamt**: richtig gelöst / gelöst, z. B. `3/4`. „Gesamt“ ist
    das Verlaufsfenster aus den Optionen („Aufbewahrte Ergebnisse (Tage)“).
  * **Richtig**: Anteil der richtigen Ergebnisse.
  * **Ø Versuche**: wie viele Versuche eine richtige Antwort im Schnitt gebraucht hat.
  * **Offen**: gestellte Aufgaben ohne Ergebnis.

  Gezählt wird im Browser aus dem Elterndokument, „heute“ ist der Kalendertag des Geräts.
  Eine Kinderkarte zeigt die Statistik nie, auch mit eingeschaltetem Schalter: das
  Kind-Dokument enthält keinen Verlauf. Die PIN der Karte schützt die Tabelle wie den Rest.

```yaml
type: custom:lerntausch-cards
child_entity: sensor.anna_status
show_approvals: true
show_statistics: true
```

## Update

Über den Marketplace auf v0.13.0 aktualisieren und Home Assistant neu starten; danach
den Browser einmal neu laden (Strg+F5), damit die neue Karte geladen wird.

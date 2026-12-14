# LernTausch v0.10.0

**Aufgaben im Panel importieren und exportieren, Zahlen wie „1.000“ und „12kg“, weniger Schreibzugriffe.**

## Neu

* **Aufgaben austauschen im Panel (AP81).** Auf der Seite **Aufgaben** des LernTausch-Panels
  gibt es jetzt den Block „Aufgaben austauschen“: alle Aufgaben als JSON oder CSV
  herunterladen, ein `lerntausch.tasks`-Dokument einfügen oder eine Datei wählen,
  **Prüfen** (schreibt nichts, zeigt was neu und was aktualisiert würde) und
  **Importieren**. Ein Dokument mit einem Fehler wird ganz abgelehnt, alle Probleme
  werden angezeigt. Nur für Eltern. Format: `docs/aufgaben_austausch.md`.

## Verbesserungen

* **Zahlen so lesen, wie ein Kind sie schreibt (AP72).** „1.000“ ist jetzt tausend (ein
  Punkt mit genau drei Ziffern danach ist ein Tausenderpunkt), „12kg“ wird auch ohne
  Leerzeichen erkannt. „0.125“ und „2.5“ bleiben Dezimalzahlen.
* **Speichern gebündelt (AP71).** Jede Aktion hat bisher sofort das ganze Dokument
  geschrieben. Jetzt werden Schreibvorgänge 10 Sekunden gesammelt, das schont
  SD-Karten. Beim Entladen und beim Beenden von Home Assistant wird sofort gespeichert.

## Update

Über den Marketplace auf v0.10.0 aktualisieren und Home Assistant neu starten. Danach den
Browser einmal neu laden, damit das Panel die neue Version zeigt.

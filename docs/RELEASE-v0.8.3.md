# LernTausch v0.8.3

**Sicherheits- und Datenfix: ein Eintrag, ein Speicher; Entitäten prüfen die Elternrechte.**

## Fehlerbehebungen

* **Kein Datenverlust mehr durch einen zweiten Eintrag (AP64).** Alle Einträge der
  Integration teilten sich denselben Speicher. Ein zweiter Eintrag hat beim Start die
  Kinder, Aufgaben und Regeln des ersten verworfen und das Ergebnis zurückgeschrieben.
  LernTausch erlaubt jetzt genau **einen** Eintrag (`single_config_entry`); der Dialog
  bricht einen zweiten Versuch mit einem Hinweis ab. Wer schon zwei Einträge hat: Es
  startet nur der Eintrag mit den Daten (dem mit den meisten Untereinträgen). Der andere
  meldet „LernTausch unterstützt nur einen Eintrag“ und kann gefahrlos gelöscht werden.
* **Kinder können ihre Klasse nicht mehr über den Regler senken (AP65).** Der
  Klassen-Regler (`number`) und der Knopf „Aufgabe anbieten“ (`button`) haben die
  Aktion ohne den Kontext des Aufrufers ausgeführt, also ohne Rechteprüfung. Jetzt
  reichen sie den Kontext weiter: Ein Kind-Konto bekommt „nur für Eltern“, Eltern und
  Automationen funktionieren wie bisher.

## Update

Über den Marketplace auf v0.8.3 aktualisieren und Home Assistant neu starten.

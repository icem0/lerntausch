# LernTausch v0.17.1

**Übungen mit Zeitraum: täglich, wöchentlich, monatlich.**

## Neu

* **Wiederholen** kennt jetzt zusätzlich **Täglich**, **Wöchentlich** und
  **Monatlich**: Pro Zeitraum kann dein Kind die Übung einmal bestehen und bekommt die
  Belohnung einmal. Bei „Wöchentlich“ wählst du den Wochentag, an dem eine neue Woche
  beginnt, bei „Monatlich“ den Tag (1–28), dazu die Uhrzeit. Standard: Montag 00:00
  (Zeitzone von Home Assistant).
* Eine Runde, die am Ende des Zeitraums nicht fertig ist, **verfällt**. Sie zählt
  nicht als „nicht bestanden“; im neuen Zeitraum startet eine neue Runde.
* **Ab / Bis**: optionale Tage, an denen die Übung läuft. Danach verfällt eine offene
  Runde ebenfalls.
* **Verlauf** unter jeder Übung: die abgeschlossenen Runden mit Datum, Kind, Ergebnis
  (bestanden, nicht bestanden, verfallen). Je Kind und Übung bleiben die letzten 30.
* Ein Neustart nach „nicht bestanden“ zieht weiter neue Aufgaben, wenn es genug gibt.

## Testen

1. Nach dem Update aus dem Marketplace eine Übung öffnen und „Wöchentlich: einmal pro
   Woche“ wählen: Wochentag und Uhrzeit erscheinen. Speichern; in der Liste steht
   „wöchentlich ab Montag 00:00“.
2. Die Übung mit dem Kind bestehen: Bis zum nächsten Wochenbeginn kommt sie nicht
   wieder.
3. Zum schnellen Testen „Täglich“ mit einer Uhrzeit kurz in der Zukunft wählen und eine
   Runde anfangen, aber nicht fertig machen: Nach der Uhrzeit (beim nächsten Abruf einer
   Aufgabe) steht die alte Runde im Verlauf als „verfallen“, eine neue läuft.
4. „Bis“ auf gestern setzen: Das Kind bekommt die Übung nicht mehr.

## Ausblick v0.17.2

Fortschritt in der Kinderkarte, Sensoren je Kind und Übung, Ereignisse und
Benachrichtigungen.

# LernTausch v0.17.0

**Übungen: gezielt üben, Belohnung für eine bestandene Übung.**

## Neu

* **Reiter „Übungen“** im Panel. Eine Übung legt fest:
  * **welche Aufgaben**: „Nach Filter“ (Fach, Klasse, Themen, nur aus bestimmten
    Sätzen, Sprache) oder „Feste Aufgaben“ (ankreuzen oder ganzen Satz übernehmen);
  * **wie viele** (X, bis 50) und **wie viele richtig** (Y), z. B. 10 und 7;
  * **für wen** (alle oder einzelne Kinder) und **welche Belohnung** (vorhandene
    wählen oder neuen Namen eintragen);
  * **Einmal** oder **Immer wieder**, und eine optionale **Wartezeit nach „nicht
    bestanden“**; ein Neustart zieht neue Aufgaben, wenn es genug gibt;
  * ob ein Elternteil jede Antwort **bestätigt**.
* **Nur der erste Versuch zählt.** Sind Y richtig, ist die Übung bestanden und die
  Belohnung wird gegeben (mit ChoreOps gebucht). Abgelaufene Aufgaben gelten als nicht
  versucht und kommen später noch einmal.
* **Sobald es eine Übung gibt, bekommt ein Kind nur noch Aufgaben aus seinen
  Übungen**, eine nach der anderen. Ohne Übung bleibt alles wie bisher.
* In der Liste je Kind der Stand („Anna: 6 von 10 erledigt, 5 richtig, braucht noch
  2“), **„Neu starten“** und ein Hinweis, wenn für ein Kind zu wenig Aufgaben passen.
  „Passende Aufgaben zählen“ zeigt das schon beim Anlegen.

## Geändert

* **Belohnungen ohne Aufgaben:** Im Reiter „Belohnungen“ gibt es nur noch Name und
  ChoreOps-Belohnung. Die Liste zeigt, welche Übungen eine Belohnung geben, und warnt,
  wenn keine.

## Migration (automatisch, einmalig)

* Jede alte Belohnung (Aufgaben + Belohnung) wird zu einer Belohnung und einer Übung
  mit genau diesen Aufgaben: X = Y = Anzahl der Aufgaben, „Immer wieder“, Bestätigung
  wie vorher. Prüfe die neuen Übungen danach und stelle X, Y und den Filter so ein,
  wie du es möchtest.

## Testen

1. Nach dem Update aus dem Marketplace *LernTausch → Übungen* öffnen: alte Belohnungen
   erscheinen als Übungen.
2. Neue Übung: Fach Mathematik, X = 5, Y = 3, ein Kind, neue Belohnung „Test“,
   „Passende Aufgaben zählen“ drücken, speichern.
3. Mit dem Kind 5 Aufgaben lösen: Der Stand in der Liste zählt mit; nach 3 richtigen
   ist die Übung bestanden und „Test“ wird gegeben (mit ChoreOps gebucht, wenn
   verknüpft).
4. „Wartezeit“ auf 1 Minute stellen, absichtlich 3 falsch antworten: Die Runde ist
   nicht bestanden, nach einer Minute startet eine neue.

## Ausblick

* v0.17.1: Zeiträume (täglich, wöchentlich, monatlich, Starttag und -zeit, Start- und
  Enddatum), Verlauf.
* v0.17.2: Fortschritt in der Kinderkarte, Sensoren, Ereignisse, Benachrichtigungen.

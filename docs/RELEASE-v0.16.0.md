# LernTausch v0.16.0

**Wer welche Aufgaben bekommt: nur noch über Aufgabensätze.**

## Geändert

* **Eine Regel statt drei:** Ein Kind bekommt genau die Aufgaben der aktiven Sätze,
  die bei ihm angehakt sind, abzüglich seiner Ausnahmen. Aufgaben ohne Satz bekommt
  niemand; das Panel zeigt sie als „Ohne Satz“.
* **Tabelle Sätze × Kinder** unter *Aufgaben → Aufgabensätze*: je Satz ein Haken pro
  Kind, „Alle (auch neue Kinder)“, „Aktiv“ und **„An Klasse anpassen“** (an: nur
  Aufgaben passend zur Klasse ±1, aus: alle Aufgaben des Satzes). Im Spaltenkopf steht
  je Kind „Aufgaben in seinen Sätzen / davon passend“.
* **Was übt jedes Kind:** seine Sätze, die Zahlen, „Zeigen“, die ausgeblendeten
  Aufgaben mit „Wieder einblenden“ und der Schalter **„Wenn nichts passt:
  Rechenaufgaben erzeugen“**.
* **Ausnahmen statt Filter:** Aufgaben ankreuzen, Kind wählen, „Für Kind
  ausblenden“. Die vier Filterfelder sind aus dem Kinder-Formular unter
  *Einstellungen* verschwunden.
* **Neue Aufgaben landen immer in einem Satz:** Import im Satz des Deck-Namens, sonst
  „Allgemein“; Aufgaben aus *Einstellungen* und dem Katalog in „Allgemein“. Der für
  Import und KI-Generator gewählte Satz bleibt im Browser gespeichert.

## Migration (automatisch, einmalig)

* Aufgaben, die in keinem Satz waren, kommen in den Satz **„Allgemein“** für alle
  Kinder.
* Alte Sätze ohne angehakte Kinder gelten weiter für alle Kinder („Alle“ ist an).
* Die Filter der Kinder werden zu **Ausnahmen**: gesperrte Aufgaben und Aufgaben
  gesperrter Themen bleiben ausgeblendet; eine Positivliste blendet alle anderen
  Aufgaben aus.
* Danach bekommt jedes Kind dieselben Aufgaben wie vorher.

## Testen

1. Nach dem Update *Aufgaben → Aufgabensätze* öffnen: „Allgemein“ ist da, bei allen
   Kindern angehakt.
2. Einen Satz für ein Kind anlegen, Aufgaben hinzufügen, nur dieses Kind anhaken:
   Die Zahlen im Spaltenkopf ändern sich sofort.
3. „An Klasse anpassen“ ausschalten: Die zweite Zahl wird gleich der ersten.
4. Eine Aufgabe für ein Kind ausblenden und wieder einblenden.

## Ausblick v0.17.0

Belohnungen ohne Aufgaben (nur Belohnung und ChoreOps) und die neue Seite
„Übungen“: welche Aufgaben, welches Kind, welcher Zeitraum, welche Erfolgsquote,
welche Belohnung.

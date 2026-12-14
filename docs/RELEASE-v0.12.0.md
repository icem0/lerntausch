# LernTausch v0.12.0

**Aufgaben mit Bild, Aufgaben von der KI, eine Sprache pro Aufgabe.**

## Neu

* **Bilder an Aufgaben (AP82).** Im Panel unter „Aufgaben“ hat jede Aufgabe jetzt die
  Spalte „Bild“: „Bild hochladen“ (PNG, JPEG, WebP oder GIF, bis 2 MB) oder „Bild
  entfernen“. Das Bild steht in der Kinder-Karte über der Frage. Gespeichert wird es unter
  `/config/www/lerntausch/`. Das Austauschformat kennt das Feld `image`; ein dort
  eingebettetes Bild (`data:image/...`) wird beim Import gespeichert.
* **Aufgaben mit KI generieren (AP83).** Voraussetzung: eine KI-Integration mit „AI Task“
  in Home Assistant, z. B. Ollama (Einstellungen → Geräte & Dienste → Ollama → „AI Task
  hinzufügen“; das Modell `qwen3:4b-instruct` ist dort voreingestellt). Dann im Panel unter „Aufgaben“ → „Aufgaben mit KI generieren“: Entität,
  Fach, Klasse, Anzahl, Sprache, Aufgabenarten und einen Wunsch (z. B. „Bayern,
  Bruchrechnung“) wählen und „Generieren“. LernTausch gibt der KI die Regeln des
  Austauschformats und einen Lehrplan-Rahmen je Fach und Klasse mit und prüft jeden
  Vorschlag wie einen Import: genau eine eindeutige Lösung, keine Freitext-Antworten,
  keine Dubletten. Fehlen danach Aufgaben, bekommt die KI einmal die Fehlerliste zurück.
  In der Vorschau kannst du einzelne Vorschläge abwählen, dann „Übernehmen“ oder „Neu
  generieren“. Erst „Übernehmen“ speichert. Die KI kann nicht im Internet suchen; den
  Lehrplan deines Landes oder ein Buchkapitel nennst du im Wunsch.
* **Sprache und Fach pro Aufgabe (AP83, AP84).** Neue Felder `lang` und `subject` im
  Austauschformat; generierte Aufgaben bekommen sie automatisch (und den Tag `ki`). Das
  Panel filtert nach Sprache, sobald Aufgaben eine haben.

## Behoben

* Viele deutsche Texte in den Optionen (Benachrichtigungen, Ruhefenster), im
  Elternteil-Formular und bei der Katalog-Aktion waren halb englisch. Sie sind neu
  geschrieben (AP84).
* Wer eine importierte oder generierte Aufgabe im Formular bearbeitet, behält jetzt Tags,
  Fach, Sprache und Bild (AP82).

## Update

Über den Marketplace auf v0.12.0 aktualisieren und Home Assistant neu starten.

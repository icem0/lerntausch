# LernTausch v0.14.0

**Aufgabensätze, Zuweisung an Kinder und Aufgaben löschen.**

## Neu

* **Aufgaben löschen** im Panel-Reiter „Aufgaben“: einzeln (Knopf in der Zeile) oder
  mehrere auf einmal (ankreuzen, „Alle … Treffer auswählen“). Vor dem Löschen kommt
  immer eine Rückfrage mit den Regeln, die die Aufgaben nutzen. Gelöscht wird auch jeder
  Verweis: aus Regeln (eine Regel ohne verbleibende Aufgabe wird mit gelöscht),
  Aufgabensätzen und den Filtern der Kinder. Nur Eltern dürfen löschen.
* **Aufgabensätze verwalten**: anlegen, benennen, aktivieren/pausieren, Kinder zuweisen,
  Aufgaben hinzufügen und entfernen, einzeln exportieren und löschen.
* **Wer bekommt was**: eine Aufgabe ohne Satz bekommt jedes Kind, dessen Klasse passt
  (wie bisher). Eine Aufgabe in Sätzen bekommt nur ein Kind, dem einer ihrer aktiven
  Sätze zugewiesen ist (kein Kind angehakt heißt: alle). Klasse und Kinderfilter gelten
  weiter. Das gilt für die Rotation der Kinderkarte und für „Prämie anfordern“.
* Das Panel zeigt je Kind, wie viele Aufgaben es bekommen kann, und filtert die Tabelle
  auf Wunsch nach Kind und nach Satz (auch „Ohne Satz“).
* **Import und KI-Generator** füllen einen Satz: wählbar im Panel; eine Datei mit
  `deck` landet ohne Wahl im gleichnamigen Satz. Der Export eines Satzes enthält nur
  dessen Aufgaben. Das Konfigurations-Backup (JSON) nimmt die Sätze mit.
* Neue WebSocket-Befehle `lerntausch/delete_tasks`, `lerntausch/save_task_set`,
  `lerntausch/delete_task_set` (siehe `docs/ws_api.md`).

## Kompatibilität

* Ohne Aufgabensätze verhält sich alles wie in v0.13.1. Sätze sind Config-Subentries
  (`task_set`) und werden nicht in den Speicher geschrieben; ein Zurückgehen auf v0.13.1
  liest den Speicher weiter.
* Das CSV-Backup der Konfiguration enthält keine Sätze (nur das JSON-Backup).

## Testen

1. Über den Marketplace auf v0.14.0 aktualisieren, Home Assistant neu starten.
2. Panel → Aufgaben: „Neuer Aufgabensatz“ anlegen, ein Kind anhaken, speichern.
3. Aufgaben ankreuzen, Satz wählen, „Zum Satz hinzufügen“; unter „Wer bekommt was“
   sinkt die Zahl beim anderen Kind.
4. Eine Aufgabe löschen: Rückfrage erscheint, nach „Ja, endgültig löschen“ ist sie weg.

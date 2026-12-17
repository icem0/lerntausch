# Release v0.20.0 — Alle Eltern entscheiden in ihrem eigenen Namen

## Was sich ändert

Bis v0.19.3 musste pro Kind ein **Genehmiger** in ChoreOps eingetragen werden —
und bei mehreren Elternkonten zusätzlich eine Zeile pro Konto. Das war
unnötig: ChoreOps prüft die Rechte ohnehin am Home-Assistant-Konto des
Elternteils, das gerade bestätigt, und der Genehmiger-Name ist nur die
Beschriftung für Protokoll und Benachrichtigungen.

- **Kein Genehmiger mehr auf der Belohnungsseite.** Unter *Kinder mit ChoreOps
  verbinden* wählst du nur noch das ChoreOps-Konto des Kindes. Das Feld
  *Genehmiger* und die Zeilen je Elternkonto sind weg, ebenso im Formular
  unter *Konfigurieren*.
- **Jedes Elternkonto kann bestätigen.** Alle Eltern sehen die wartenden
  Anfragen und entscheiden jeweils mit ihrem eigenen Home-Assistant-Konto.
  LernTausch schickt dieses Konto mit und verwendet als ChoreOps-Name dessen
  Anzeigenamen. Eine Entscheidung ohne Konto (etwa beim Ablauf einer Aufgabe)
  heißt in ChoreOps „LernTausch".
- **Alte Zuordnungen bleiben gültig.** Gespeicherte Genehmiger-Angaben werden
  beim Laden gelesen und verworfen; die Zuordnung funktioniert unverändert
  weiter.
- **Die Anfrage kommt bei allen Eltern an.** Eine Antwort, die auf Bestätigung
  wartet, wird an jedes Benachrichtigungsziel der Eltern geschickt.
- **Die Freigabe-Erinnerung erscheint nur, wenn sie stimmt.** Die
  Benachrichtigung „Antwort wartet" kommt nur noch bei tatsächlich wartenden
  Antworten oder bei einem Reparatur-Hinweis.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch" oben muss **v0.20.0** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

## Geprüft

- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Build des
  Frontend-Moduls.
- Legacy-Zuordnungen mit `approver_name` und `parent_approvers` laden ohne
  Fehler; die alten Felder werden verworfen.
- ChoreOps-Aufrufe tragen den Namen des entscheidenden Kontos, beim Ablauf und
  in der Brücke „LernTausch".

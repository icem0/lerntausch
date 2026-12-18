# Beispiele

| Datei | Wofür |
|-------|-------|
| [`tasks-complete.json`](tasks-complete.json) | Vollständiges Beispiel mit allen Notiztypen und allen optionalen Feldern. |
| [`aufgaben.json`](aufgaben.json), [`aufgaben.csv`](aufgaben.csv) | Aufgaben zum Importieren (Format `lerntausch.tasks`, siehe [`../task-format.md`](../task-format.md)). |
| [`dashboard-eltern.yaml`](dashboard-eltern.yaml) | Eltern-Dashboard: die Elternkarte (offene Freigaben und der Stand aller Kinder), eine Kachel mit Fortschritt je Kind, Klasse und „Nächste Aufgabe starten“. |
| [`dashboard-kind.yaml`](dashboard-kind.yaml) | Dashboard für ein Kind, z. B. auf einem Tablet: die Kinderkarte mit Level, Punkten, Serie und der offenen Aufgabe. |
| [`dashboard-mushroom.yaml`](dashboard-mushroom.yaml) | Der Fortschritt in einer Mushroom-Vorlagenkarte (Mushroom aus dem Marketplace nötig). |

## Ein Dashboard übernehmen

1. **Einstellungen → Dashboards → Dashboard hinzufügen → Neu beginnen**, Namen vergeben.
2. Das neue Dashboard öffnen, oben rechts den **Stift**, dann im Drei-Punkte-Menü
   **Raw-Konfigurationseditor**.
3. Den Inhalt der YAML-Datei einfügen und speichern. Das Kinder-Dashboard und die
   Elternkarte laufen ohne Änderung; nur Kacheln und Steuerung brauchen die Namen
   deiner Entitäten.

Die Entitäten heißen nach dem **Eintrag und dem Kind**: bei einem Eintrag „LernTausch“
`sensor.lerntausch_anna_status`, `number.lerntausch_anna_klassenstufe` und
`button.lerntausch_anna_herausforderung_anbieten` (in einer englischen Installation
`..._grade` und `..._offer_challenge`). Ein kurzes `sensor.anna_status` gibt es nicht.
Die genauen Namen stehen unter **Einstellungen → Geräte & Dienste → LernTausch →
Entitäten**. Bequemer: nach dem Einfügen die Kachel im Karteneditor öffnen und die
Entität aus der Liste wählen.

Ohne YAML geht es auch: Dashboard → Stift → **Karte hinzufügen** → Reiter **„Nach
Karte“** → „LernTausch“ suchen. Bei der Kinderkarte wählst du das Kind aus einer
Namensliste oder lässt **Automatisch** stehen (das angemeldete Kind).

Wer das Dashboard nur für Eltern sichtbar machen will: in den Einstellungen des
Dashboards **„Nur für Administratoren“** einschalten. Ein Kinderkonto sieht in der
Elternkarte ohnehin keine Daten, nur den Satz „Diese Karte ist für Elternkonten.“

## Die beiden Karten

Seit v0.18.0 hat LernTausch **zwei Karten** (siehe
[`../RELEASE-v0.18.0.md`](../RELEASE-v0.18.0.md)):

| Typ | Karte | Wofür |
|-----|-------|-------|
| `custom:lerntausch-child-card` | **LernTausch – Kind** | Level, Punkte, Serie, Abzeichen, die offene Aufgabe und der Stand der Übung |
| `custom:lerntausch-parent-card` | **LernTausch – Eltern** | die offenen Freigaben (mit dem Hinweis, was die Freigabe auslöst) und alle Kinder |

Die Elternkarte braucht **keine Auswahl** — sie spricht für alle Kinder des
Eintrags. Der alte Typ `custom:lerntausch-cards` funktioniert weiterhin (er
ist jetzt die Kinderkarte), steht aber nicht mehr im Karten-Picker.

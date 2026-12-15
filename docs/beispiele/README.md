# Beispiele

| Datei | Wofür |
|-------|-------|
| [`aufgaben.json`](aufgaben.json), [`aufgaben.csv`](aufgaben.csv) | Aufgaben zum Importieren (Format `lerntausch.tasks`, siehe [`../aufgaben_austausch.md`](../aufgaben_austausch.md)). |
| [`dashboard-eltern.yaml`](dashboard-eltern.yaml) | Eltern-Dashboard: die Elternkarte (offene Freigaben und der Stand aller Kinder), eine Kachel mit Fortschritt je Kind, Klasse und „Aufgabe stellen“. |
| [`dashboard-kind.yaml`](dashboard-kind.yaml) | Dashboard für ein Kind, z. B. auf einem Tablet: die Kinderkarte mit Level, Punkten, Serie und der offenen Aufgabe. |
| [`dashboard-mushroom.yaml`](dashboard-mushroom.yaml) | Der Fortschritt in einer Mushroom-Vorlagenkarte (Mushroom aus dem Marketplace nötig). |

## Ein Dashboard übernehmen

1. **Einstellungen → Dashboards → Dashboard hinzufügen → Neu beginnen**, Namen vergeben.
2. Das neue Dashboard öffnen, oben rechts den **Stift**, dann im Drei-Punkte-Menü
   **Raw-Konfigurationseditor**.
3. Den Inhalt der YAML-Datei einfügen, **anna**/**ben** durch die Namen deiner Kinder
   ersetzen und speichern.

Die Entitäten heißen nach dem Namen des Kindes: `sensor.<name>_status`,
`number.<name>_klassenstufe`, `button.<name>_herausforderung_anbieten` (in einer
englischen Installation `..._grade` und `..._offer_challenge`). Die genauen Namen stehen
unter **Einstellungen → Geräte & Dienste → LernTausch → Entitäten**.

Wer das Dashboard nur für Eltern sichtbar machen will: in den Einstellungen des
Dashboards **„Nur für Administratoren“** einschalten. Ein Kind sieht in der Elternkarte
ohnehin nur sich selbst, keine Freigaben und keine Statistik.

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

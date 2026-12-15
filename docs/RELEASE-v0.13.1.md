# LernTausch v0.13.1

**Beispiel-Dashboards und eine Checkliste für den Marketplace-Katalog (AP23).**

## Neu

* **Beispiel-Dashboards** in [`docs/beispiele/`](beispiele/README.md), zum Einfügen im
  Raw-Konfigurationseditor:
  * `dashboard-eltern.yaml`: Elternkarte mit Freigaben und Statistik, eine Kachel mit
    Fortschritt je Kind, Klasse und „Aufgabe stellen“.
  * `dashboard-kind.yaml`: die Karte eines Kindes, z. B. für ein Tablet.
  * `dashboard-mushroom.yaml`: der Fortschritt in einer Mushroom-Vorlagenkarte.
* **Elternanleitung:** neuer Abschnitt „Der Fortschritt in einer Kachel“
  (`custom:lerntausch-progress`) und Verweis auf die Beispiele.
* **Katalog-Checkliste** in `docs/marketplace.md` für den Pull Request in den
  Marketplace-Katalog (`hacs/default`). Offen ist dort nur noch: Screenshots im README.

## Geändert

* Die offenen Fragen Q6-Q13 im Arbeitsplan sind als entschieden markiert; der
  Changelog verlinkt die Notizen von v0.11.0.
* Ein Test prüft, dass die Beispiel-Dashboards gültiges YAML sind und nur Optionen der
  Karte nutzen, die es gibt.

Am Code der Integration und der Karte ändert sich nichts.

## Update

Über den Marketplace auf v0.13.1 aktualisieren und Home Assistant neu starten.

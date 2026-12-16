# Der Sicht-Test der Karten (v0.18.0)

Die Karten sind **Web Components**: ob sie wirklich etwas anzeigen, sieht man
nur im Browser. Dieser Ordner richtet eine echte Home-Assistant-Instanz ein
und knipst die beiden Karten.

Er hat vier Fehler gefunden, die kein Unit-Test sehen konnte:

| Fehler | Wie er auffiel |
|--------|-----------------|
| Das **Kind-Formular war tot** auf einer frischen Installation (das Notify-Dropdown hatte keine Auswahl, und Core weist auch den leeren Wert ab). | Das Formular liess sich nicht abschicken. |
| Die **Punkte, die Serie und die Abzeichen** waren bei jedem Neustart weg (`child_from_subentry` nahm die sechs neuen Felder nicht mit). | Die Karte zeigte nach dem Neustart wieder „Level 1, 0 Punkte". |
| Die **Schulart** stand als englischer Schluessel („mittelschule") statt als Name. | Im Screenshot. |
| Die **Wochenbalken** waren an Tagen ohne Aufgabe gruen. | Im Screenshot. |

## Aufruf

```bash
# 1. Home Assistant (2026.11.0 oder neuer) auf 127.0.0.1:8123
pip install "homeassistant==2026.11.0" "home-assistant-frontend"
hass -c /root/ha-config

# 2. die Integration in den Konfigurationsordner legen
cp -r custom_components/lerntausch /root/ha-config/custom_components/

# 3. die Karten einrichten (Konto, Kind, Aufgaben, offene Freigabe)
node tests/frontend-e2e/setup.mjs

# 4. knipsen
node tests/frontend-e2e/shots.mjs
```

Das Dashboard der Test-Instanz (YAML-Modus) braucht die beiden Karten:

```yaml
# /root/ha-config/ui-lovelace.yaml
title: LernTausch
views:
  - title: Kind
    path: kind
    cards:
      - type: custom:lerntausch-child-card
        child_entity: sensor.<eintrag>_<kind>_status
  - title: Eltern
    path: eltern
    cards:
      - type: custom:lerntausch-parent-card
```

## Werkzeuge

| Datei | Was sie tut |
|-------|-------------|
| `ha.mjs` | Anmelden, WebSocket und REST -- der Klient der Test-Instanz. |
| `setup.mjs` | Richtet die Instanz ein: Kindkonto, Kind als Untereintrag, Aufgaben, eine offene Aufgabe, Punkte und Abzeichen im Zustand. |
| `shots.mjs` | Knipst die Kinderkarte, die Elternkarte und das Panel. |

Der Browser kommt von Playwright (`npx playwright install chromium`); ein
vorhandenes Chromium kann über `CHROMIUM` benannt werden.

## Was der Test nicht ersetzt

Der Test zeigt die Karten in **einem** Browser und in **einer** Sprache. Er
sagt nichts über den dunklen Modus, über ein Tablet im Hochformat oder über
einen Bildschirmleser -- dafür bleiben die Tests der Karten (`frontend/src/`)
und die Handprüfung auf dem eigenen Gerät.

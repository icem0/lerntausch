# LernTausch v0.11.0

**Die Karte wird auch ein Feature: der Fortschritt des Kindes in der Tile-Karte.**

## Was neu ist

Ein *Card Feature* ist die kleine Steuerung am unteren Rand einer Kachelkarte
(Home Assistant bringt dort einen Helligkeitsregler oder eine Reihe von
Lüfterstufen mit). Ein Feature ist ein Custom Element: die Karte erzeugt es,
gibt ihm `hass` und den **Kontext** (die Entität, um die es in der Karte geht)
und erwartet, dass es etwas anzeigt -- oder nichts.

LernTausch meldet jetzt ein Feature an:

```yaml
type: tile
entity: sensor.anna_status
features:
  - type: custom:lerntausch-progress
```

Es zeigt den **Fortschritt** des Kindes, dessen Status-Sensor die Kachel
zeigt: die Phase in Worten, die Versuche und das Ablauf-Fenster.

* Für eine Kachel über einen anderen Sensor zeigt das Feature **nichts** an --
  der Feature-Picker bietet es nur dort an, wo es etwas zu sagen hat
  (`isSupported`).
* Das Feature liest **nur** `hass.states`: kein Rundlauf, keine WebSocket-Frage,
  keine Rechtefrage. Die Attribute eines Status-Sensors sind die Whitelist von
  AP35, also steckt nichts darin, das nicht gesehen werden darf.
* Die Texte kommen aus den **Backend-Übersetzungen** (AP52) -- eine deutsche
  Oberfläche zeigt deutsche Wörter, nicht englische.

Damit ist das Versprechen aus dem Arbeitsplan (D1/Q1: „Mushroom-kompatibel")
eingelöst: die Karte funktioniert ohne Fremd-Code, und wer lieber eine
Mushroom-Karte baut, bekommt den Fortschritt über deren `features:`-Liste.

## Technisch

- `frontend/src/card-feature.ts` -- das Element, die Anmeldung und die
  Unterstützungsprüfung; `frontend/src/card-feature.test.ts` -- 7 vitest-Tests.
- `frontend/src/index.ts` -- der Eintrag in `window.customCardFeatures`.
- `tests/ha/test_frontend_card.py` -- der Vertrag des gebauten Moduls.

## Update

Wie üblich: **Settings → Marketplace → LernTausch → Update**, oder das
Release aus dem Repository herunterladen und die Integration aktualisieren. Die
Konfiguration und der Fortschritt der Kinder bleiben erhalten; die
Status-Dokumente der älteren Releases werden beim Laden in die Zeitzone der
Home Assistant übersetzt (das ist seit v0.9.0 so).

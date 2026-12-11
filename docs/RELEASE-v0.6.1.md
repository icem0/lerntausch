# LernTausch v0.6.1

**Hotfix: der Einrichtungsdialog lädt wieder.**

In v0.6.0 ließ sich die Integration zwar installieren, aber nicht mehr
einrichten: Nach *Einstellungen → Geräte & Dienste → Integration hinzufügen →
LernTausch* meldete Home Assistant

> Der Konfigurationsfluss konnte nicht geladen werden:
> `{"message":"Invalid handler specified"}`

## Die Ursache

Die ChoreOps-Anbindung (AP75) importierte `HomeAssistant` aus dem Paketwurzel
`homeassistant`:

```python
from homeassistant import HomeAssistant
```

Home Assistant exportiert diese Klasse aber nur noch aus
`homeassistant.core`. Auf Core 2026.10 und 2026.11 wirft der Import deshalb
`ImportError`, und weil `config_flow.py` diesen Import auf Modulebene hat,
konnte Core den Config-Flow gar nicht erst laden — genau das ist „Invalid
handler specified". Der Fehler steckte seit 0.5.0 nicht im Code, sondern kam
mit dem AP75-Commit in 0.6.0.

## Der Fix

`config_flow.py` importiert die Klasse jetzt aus dem richtigen Modul:

```python
from homeassistant.core import HomeAssistant
```

Sonst ändert sich nichts. Kein gespeichertes Dokument ändert seine Form, keine
Entität, kein Dienst, keine Karte. Das Update ist ein reiner Austausch.

## Warum das nicht wieder passiert

Der bisherige echte-HA-Test lag unter `tests/ha`, wo `conftest.py` ein
**nachgebautes** `homeassistant`-Paket installiert. Er wurde deshalb nie
wirklich gegen Core ausgeführt — und war seit AP15 zusätzlich veraltet (er
erwartete noch `children` im Einrichtungsformular).

- Der Test liegt jetzt unter `tests/realha` (ohne Shim) und prüft gegen den
  echten Core: **jedes** Modul der Integration importiert, der Handler wird
  registriert, das Formular erscheint, ein leerer Titel wird abgelehnt und ein
  gültiger Titel legt den Eintrag an.
- Ein neuer CI-Job `realha` installiert `homeassistant==2026.11.0` und führt
  genau diesen Test aus. Der Fehler aus 0.6.0 lässt ihn fehlschlagen — das ist
  nachgewiesen, nicht behauptet.
- `async_register_frontend` meldet jetzt außerdem sauber, wenn kein
  HTTP-Server da ist, statt den Eintrag scheitern zu lassen.

## Update

Über **Einstellungen → Marketplace → LernTausch → Aktualisieren** (oder das
Release-Archiv). Danach Home Assistant neu starten und die Integration wie
gewohnt einrichten.

# Release v0.18.4 — Dashboard einrichten ohne Raten

Beim Nachklicken in einem echten Home Assistant 2026.12 hakte die Einrichtung
der Karten an mehreren Stellen. Dieses Release behebt das.

## Was sich ändert

- **Die Kinderkarte fragt nach dem Kind per Namensliste.** Bisher kam Home
  Assistants Entitätsauswahl, in der jeder LernTausch-Sensor „Status“ hieß (mit
  den Übungs-Sensoren dazwischen). Jetzt stehen dort die Namen deiner Kinder.
- **„Automatisch“ ist die Voreinstellung.** Meldet sich ein Kind mit seinem
  eigenen Konto an, zeigt die Karte immer dieses Kind. Für das Tablet des Kindes
  muss nichts mehr eingestellt werden. Mit nur einem Kind zeigt die Karte es auch
  auf dem Elternkonto.
- **Die Karte sagt, was fehlt.** Ohne gewähltes Kind (bei mehreren Kindern) oder
  mit einer Entität, die es nicht gibt, stand bisher „Keine offene Aufgabe …
  Alles erledigt – stark!“. Jetzt steht dort, was zu tun ist.
- **Die Voreinstellung einer neuen Karte wirkte nie** (`getStubConfig` fehlte an
  der Karte). Behoben.
- **Die Anleitung nannte falsche Entitätsnamen.** Home Assistant setzt den Namen
  des LernTausch-Eintrags und den des Kindes zusammen: bei einem Eintrag
  „LernTausch“ heißt Annas Status `sensor.lerntausch_anna_status`, nicht
  `sensor.anna_status`. Die Beispiel-Dashboards, die Elternanleitung und das
  README sind korrigiert, ein Test prüft die Namen in den Beispielen.
- **Schritt-für-Schritt in der Elternanleitung**: Stift → „Karte hinzufügen“ →
  Reiter „Nach Karte“ → „LernTausch“ suchen. Unter „Nach Entität“ findet die
  Suche die Karten nicht.

## Bestehende Dashboards

Eine Kinderkarte mit `child_entity` läuft weiter wie bisher. Steht dort eine
Entität, die es nicht gibt (z. B. `sensor.anna_status` aus einer alten
Anleitung), sagt die Karte das jetzt; im Editor das Kind neu wählen.

## Update

Über den Marketplace aktualisieren und Home Assistant neu starten. Danach den
Browser einmal neu laden.

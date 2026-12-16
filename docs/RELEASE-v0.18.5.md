# Release v0.18.5 — Die richtigen Karten unter „Nach Entität“

## Was war los

Wer unter **Karte hinzufügen → Nach Entität** einen LernTausch-Sensor wählte
(z. B. „Familie Anna Status“), bekam unter **Community** nur Vorschläge
anderer Karten. Ist **Bubble Card** aus dem Marketplace installiert, schlägt
sie für jeden Sensor eine eigene Schaltfläche vor. Diese „Bubble Card“ ist
keine LernTausch-Karte: Sie zeigt nur den Rohwert des Sensors (`idle`) und
hat nichts LernTausch-Eigenes zum Einstellen.

## Was sich ändert

- **Die LernTausch-Karten schlagen sich selbst vor.** Unter „Nach Entität“
  stehen für jeden LernTausch-Sensor jetzt **LernTausch – Kind - <Name>**
  (schon auf das Kind des Sensors eingestellt, auch bei Übungs-Sensoren) und
  **LernTausch – Eltern**, vor den fremden Vorschlägen.
- **Elternanleitung:** beide Wege beschrieben, mit dem Hinweis zu Bubble Card.

Geprüft in einem echten Home Assistant 2026.12.2 mit installierter Bubble
Card: Vorschlag antippen legt die Kinderkarte für Anna an, der Editor zeigt
„Kind: Anna“, PIN und Titel.

## Bestehende Dashboards

Eine schon angelegte Bubble Card für einen LernTausch-Sensor einfach löschen
und stattdessen **LernTausch – Kind** hinzufügen.

## Update

Über den Marketplace aktualisieren und Home Assistant neu starten. Danach den
Browser einmal neu laden.

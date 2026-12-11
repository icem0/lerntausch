# LernTausch v0.7.2

**Hotfix: Mit einer ChoreOps-Zuordnung lädt LernTausch wieder.**

## Fehlerbehebung

Hatte eine ChoreOps-Zuordnung einen vorhandenen Belohnungs-Sensor, konnte
Home Assistant den LernTausch-Eintrag nicht laden. Karte, Panel und Entities
fehlten dann ganz. Ursache war ein Aufruf, den es in Home Assistant so nicht
gibt. Die ChoreOps-Brücke nutzt jetzt die richtige Core-Funktion.

Die Tests prüfen das jetzt auch gegen ein echtes Home Assistant 2026.11.

## Update

Im Marketplace auf **0.7.2** aktualisieren und Home Assistant neu starten.
Gespeicherte Daten und Konfiguration bleiben unverändert.

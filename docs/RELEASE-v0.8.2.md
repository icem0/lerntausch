# LernTausch v0.8.2

**Hotfix: Die ChoreOps-Hälfte kann den Konfigurationsfluss nicht mehr killen.**

## Fehlerbehebung

Nach v0.8.1 (das den 500er im ChoreOps-Formular behoben hat) bleibt eine strukturelle
Lücke: die beiden ChoreOps-Formulare wurden auf Modulebene in den Config-Flow importiert.
Konnte eines dieser Module nicht geladen werden – eine umbenannte Core-API, eine fehlende
Abhängigkeit –, lud der **ganze** Dialog nicht:

> Der Konfigurationsfluss konnte nicht geladen werden: 500 Internal Server Error

ChoreOps ist aber ein optionaler Nachbar: es darf den Rest nicht mitreißen. Der Import
passiert jetzt **erst im Menüpunkt**; ein fehlschlagender Import kostet nur die zwei
ChoreOps-Menüpunkte, der Dialog lädt immer. Ein Mapping, das schon existiert, bleibt
editierbar.

Zwei Dinge kommen mit:

* `async_setup_entry` und `async_unload_entry` geben nichts mehr zurück – Home Assistant
  2026.11+ liest den Erfolg aus Exceptions, nicht aus einem Boolean.
* Der Test gegen ein echtes Home Assistant öffnet jetzt **alle** Formulare (jeden
  Subentry-Flow und den Options-Flow), nicht nur den Start-Dialog. Ein Flow, der dort eine
  Ausnahme wirft, ist ein 500 im Dialog – der Test sieht das jetzt.

Geprüft gegen Home Assistant **2026.11.0** und **2026.12.2**.

## Update

Im Marketplace auf **0.8.2** aktualisieren und Home Assistant neu starten.
Gespeicherte Daten und Konfiguration bleiben unverändert.

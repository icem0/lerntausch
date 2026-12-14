# LernTausch v0.10.1

**Pflege-Release: abgesicherte Veröffentlichung, aufgeräumte Doku.** Für dich ändert sich
in Home Assistant nichts.

## Geändert

* **Releases nur nach grünen Tests (AP70).** Die automatische Veröffentlichung läuft jetzt
  erst, wenn alle Tests auf dem Stand grün sind. Die Prüf-Actions für den Marketplace und
  hassfest sind auf feste Versionen gepinnt, und ein zusätzlicher Test läuft gegen
  Home Assistant 2026.12.2.
* **CI-Pflege (AP69).** Das Frontend baut mit Node 22; die Entwicklungswerkzeuge stehen an
  einer Stelle (`pyproject.toml`, Gruppe `dev`).
* **Doku (AP73, AP74).** Neu: `CHANGELOG.md`. `docs/STATUS.md` zeigt den aktuellen Stand und
  die offenen Punkte; die Elternanleitung empfiehlt klar ein eigenes Home Assistant-Konto
  pro Kind (die Karten-PIN steht im Dashboard-YAML im Klartext). Die Arbeitspaket-Verweise
  in den Code-Kommentaren sind deutlich weniger geworden.

## Update

Über den Marketplace auf v0.10.1 aktualisieren und Home Assistant neu starten.

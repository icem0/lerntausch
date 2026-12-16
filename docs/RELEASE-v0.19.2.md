# Release v0.19.2 — Die Übungen lassen sich wieder speichern

## Was war los

Auf der Seite **Übungen** (LernTausch-Seite) stand beim Speichern nur
`[object Object]`. Das Speichern selbst ging — die Übung wurde angelegt —, aber
das Dokument, das die Seite direkt danach liest, war schon wieder weg.

Der Grund ist eine race condition zwischen dem Schreiben und dem Neuladen des
Eintrags: Ein Schreibvorgang der Seite lädt den Config-Eintrag neu (der
Fortschritts-Sensor einer neuen Übung braucht eine neue Entität). Beim
Neuladen nimmt das Unload den Coordinator aus `hass.data` — für einen Moment
gibt es keinen LernTausch-Eintrag mehr, und genau in diesem Moment kam das
Lesen der Seite:

```
websocket: no LernTausch entry is set up on this Home Assistant
```

Auf der Seite stand davon nur `[object Object]`, weil Home Assistant auf einen
abgelehnten WebSocket-Befehl mit einem **Objekt** (`code` und `message`)
antwortet, nicht mit einem `Fehler` — und die Seite das Objekt als Text
darstellte.

## Was sich ändert

- **Der Eintrag bleibt während des Neuladens erreichbar.** Der Coordinator des
  neu ladenden Eintrags wartet in einer Ablage, die Auflösung findet ihn dort;
  das Setup des neu geladenen Eintrags leert die Ablage wieder. Das Lesen nach
  dem Schreiben wird also beantwortet — mit dem Dokument, in dem die neue
  Übung steht.
- **Fehler stehen im Klartext da.** Die Seite entpackt die Antwort von Home
  Assistant (`message`, notfalls `code`) statt sie als `[object Object]`
  anzuzeigen. Das gilt für alle Seiten, nicht nur für die Übungen.

Dazu kommt die mit v0.19.2 veröffentlichte Arbeit an den Genehmigern: Die Seite
„Belohnungen" führt **eine Zeile pro Elternkonto**, wenn mehrere Eltern bestätigen
dürfen — jeder Elternteil trägt den ChoreOps-Namen ein, in dem er selbst
bestätigt.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch" oben muss **v0.19.2** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

## Geprüft

- Echtes Home Assistant 2026.11.0 und 2026.12.2: eine Übung speichern und das
  Dokument sofort danach lesen — beide werden beantwortet, die Übung steht im
  Dokument. Ohne die Korrektur genau der Fehler von oben.
- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Build des
  Frontend-Moduls.

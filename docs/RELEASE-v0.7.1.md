# LernTausch v0.7.1

**Aufgaben austauschen wie bei Anki, und das Config-Panel lädt wieder.**

## Was neu ist

### Aufgaben exportieren und importieren

*Aktionen → LernTausch → Aufgaben exportieren* (und → *Aufgaben importieren*)

Ein eigenes Austauschformat (`lerntausch.tasks`) enthält **nur Aufgaben**. Es
gibt vier Notiztypen, angelehnt an Anki:

| Typ | Lösung |
|-----|--------|
| `number` | genau eine Zahl (das Kind darf `2,5` oder `2.5` tippen) |
| `choice` | genau eine von 2–8 festen Optionen |
| `text` | eine kurze Antwort aus einer festen Liste von Schreibweisen |
| `cloze` | Lückentext `{{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland}}`, eine Aufgabe je Lücke |

Das Format gibt es als JSON oder als CSV mit Ankis Kopfzeilen
(`#separator:Semicolon`, `#deck:`).

**Jede Aufgabe hat genau eine eindeutig prüfbare Lösung.** Ein Stapel mit
einer mehrdeutigen Aufgabe wird ganz abgelehnt, und die Meldung nennt alle
Probleme auf einmal. Mehrdeutig heißt zum Beispiel: eine lange
Freitextantwort, mehrere richtige Optionen, die Antwort steht schon in der
Frage, oder eine Zahl wie `1.234`, bei der unklar ist, ob der Punkt ein
Tausender- oder ein Dezimalpunkt ist.

Mit **Nur prüfen** testest du eine Datei, ohne etwas zu schreiben. Ein Import
legt neue Aufgaben an und aktualisiert vorhandene, er löscht aber nie etwas.

Format und Beispiele stehen in `docs/aufgaben_austausch.md` und
`docs/beispiele/`.

### Fehlerbehebung: Das Config-Panel lädt wieder

Die WebSocket-Befehle des Panels schicken ihre Antwort jetzt wirklich ab.
Vorher blieb die Seite bei „Lade …“ hängen.

## Update

Im Marketplace auf **0.7.1** aktualisieren und Home Assistant neu starten.
Gespeicherte Daten und Konfiguration bleiben unverändert.

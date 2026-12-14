# Aufgaben austauschen: das Format `lerntausch.tasks` (AP81)

LernTausch kann **Lernaufgaben** exportieren und importieren – nur Aufgaben,
ohne Kinder, Regeln oder Fortschritt. So lassen sich Aufgabenstapel von Hand
oder in einer Tabelle schreiben, zwischen Familien weitergeben oder von einem
anderen Werkzeug erzeugen. Das Konfigurations-Backup (`lerntausch.config`,
AP22) bleibt davon unberührt.

## Die harte Regel: eine Lösung, maschinell prüfbar

Jede Aufgabe muss **genau eine, eindeutig und automatisch prüfbare Lösung**
haben. Es gibt keine Freitext-Bewertung und keinen Interpretationsspielraum.
Ein Dokument, in dem auch nur eine Aufgabe diese Regel verletzt, wird **als
Ganzes abgelehnt**. Die Fehlermeldung nennt dann **alle** Probleme auf einmal,
jeweils mit Position und Id, und es wird nichts geschrieben.

## Anleihen bei Anki

| Anki | LernTausch |
|------|------------|
| **Notiz** mit **Notiztyp** (Basic, Cloze, …) | `note` mit `type`: `number`, `choice`, `text`, `cloze` |
| Eine Notiz erzeugt mehrere **Karten** (Cloze: eine je `c1`, `c2`, …) | Eine Cloze-Notiz erzeugt eine **Aufgabe je Lücke**, Id `<id>-c<N>` |
| Cloze-Syntax `{{c1::Antwort::Hinweis}}` | Dieselbe Syntax, dazu Alternativen mit `\|`: `{{c1::Köln\|Koeln}}` |
| Text-Import mit Kopfzeilen `#separator:`, `#deck:`, `#columns:` | Dieselben Kopfzeilen im CSV-Format |
| Tags mit Leerzeichen getrennt | Ebenso (`tags`-Spalte) |
| Update über die erste Spalte bzw. GUID | Update über die `id` (gleiche Id → Aufgabe wird aktualisiert) |
| `.apkg` (SQLite-Paket) | **Nicht unterstützt.** Anki-Rückseiten sind Freitext und damit nicht eindeutig prüfbar. |

Anders als Anki lehnt LernTausch zwei Dinge ab: dieselbe Lückennummer
mehrfach (Anki fragt beide Lücken auf einer Karte, hier hat eine Aufgabe genau
eine Antwort) und verschachtelte Klammern.

## Die vier Notiztypen

| `type` | Felder | Aufgabenart | Die eine Lösung |
|--------|--------|-------------|-----------------|
| `number` | `question`, `answer` (Zahl) | Mathe | Genau eine Zahl. Höchstens 6 Nachkommastellen. Das Kind darf `2,5` oder `2.5` tippen. |
| `choice` | `question`, `options` (2–8), `correct` | Multiple Choice | **Genau eine** richtige Option, als Index ab 0 oder als Optionstext. |
| `text` | `question`, `answers` | Kurzantwort | Eine Liste aller akzeptierten Schreibweisen. |
| `cloze` | `text` | Kurzantwort je Lücke | Die Antwort der Lücke, Alternativen mit `\|` getrennt. |

Für alle Typen gelten `id` (Pflicht: Kleinbuchstaben, Ziffern und `-._:`,
höchstens 80 Zeichen), `grade` (optional, 1–12) und `tags` (optional), seit
v0.11.0 außerdem (alle optional):

| Feld | Inhalt |
|------|--------|
| `subject` | Fach-Schlüssel in Kleinbuchstaben, z. B. `math`, `german`, `english`, `geography` |
| `lang` | Sprache der Aufgabe als ISO-639-Code, z. B. `de`, `en`, `tr` |
| `image` | Bild zur Aufgabe: `/lerntausch/media/<datei>`, `/local/<datei>` (aus `/config/www`), `https://...` oder eingebettet als `data:image/png;base64,...` (PNG, JPEG, WebP, GIF, höchstens 2 MB). Ein eingebettetes Bild speichert der Import unter `/config/www/lerntausch/` und merkt sich den Pfad. Der Bildpfad darf die Lösung nicht enthalten (`/local/paris.png` zur Frage nach der Hauptstadt Frankreichs wird abgelehnt). |

## Was abgelehnt wird (und warum)

| Regel | Grund |
|-------|-------|
| Kurzantworten haben höchstens **4 Wörter** und **50 Zeichen** | Längerer Freitext lässt sich nicht ohne Auslegung bewerten. |
| Eine Kurzantwort ist **keine reine Zahl** | Dafür gibt es `number`, dessen Prüfer `2,5` und `2.5` gleich liest. |
| Zwei Schreibweisen, die der Prüfer **nicht unterscheidet** (`Bär`/`bar`), sind verboten | Der Prüfer ignoriert Groß-/Kleinschreibung und Akzente. Die Liste würde einen Unterschied vortäuschen, den es nicht gibt. |
| Multiple-Choice-Optionen, die sich **nur in der Schreibweise** unterscheiden, sind verboten | Die Auswahl wäre sonst mehrdeutig. |
| **Mehrere** richtige Optionen sind verboten | Die Karte bietet nur eine Auswahl an. |
| Die Antwort darf **nicht in der Frage** stehen (auch nicht im Cloze-Hinweis) | Sonst wäre die Aufgabe keine. |
| Die Antwort darf **nicht in der Id** stehen (`hauptstadt-paris`) | Die Id reist bis zur Karte des Kindes (AP40). |
| **Unbekannte Felder** sind verboten (`anwser`) | Ein Tippfehler darf die Lösung nicht stillschweigend verschlucken. |
| CSV: `1.234` ist verboten | Tausenderpunkt oder Dezimalpunkt? Schreibe `1234` oder `1,234`. |
| Unbekanntes `format` oder unbekannte `version` | Wird abgelehnt, nicht geraten. |

Nach diesen Regeln prüft der Import jede Aufgabe noch einmal mit ihrem
**eigenen Prüfer**: Die hinterlegte Lösung muss als richtig bewertet werden.

## JSON (kanonisch)

Siehe [beispiele/aufgaben.json](beispiele/aufgaben.json):

```json
{
  "format": "lerntausch.tasks",
  "version": 1,
  "deck": "Beispiel Klasse 5",
  "notes": [
    {"id": "rechnen-7x8", "type": "number", "question": "7 · 8 = ?", "answer": 56, "grade": 3},
    {"id": "hauptstadt-fr", "type": "choice", "question": "Was ist die Hauptstadt von Frankreich?",
     "options": ["Lyon", "Paris", "Marseille"], "correct": 1},
    {"id": "englisch-hund", "type": "text", "question": "Was heißt 'Hund' auf Englisch?",
     "answers": ["dog"]},
    {"id": "staedte-de", "type": "cloze",
     "text": "{{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland::Land}}."}
  ]
}
```

Aus der Cloze-Notiz werden zwei Aufgaben:

- `staedte-de-c1`: „[…] ist die Hauptstadt von Deutschland.“ → `Berlin`
- `staedte-de-c2`: „Berlin ist die Hauptstadt von [… (Land)].“ → `Deutschland`

## CSV (Tabelle, Anki-Kopfzeilen)

Siehe [beispiele/aufgaben.csv](beispiele/aufgaben.csv). Die Spalten sind
`id;type;question;answer;options;grade;tags;subject;lang;image`. Pflicht sind
nur `id`, `type` und `question`; ältere Dateien ohne die letzten drei Spalten
gehen weiter.

```
#separator:Semicolon
#deck:Beispiel Klasse 5
id;type;question;answer;options;grade;tags
rechnen-7x8;number;7 · 8 = ?;56;;3;
hauptstadt-fr;choice;Was ist die Hauptstadt von Frankreich?;Paris;Lyon|Paris|Marseille;;erdkunde
englisch-hund;text;Was heißt 'Hund' auf Englisch?;dog;;;englisch
staedte-de;cloze;{{c1::Berlin}} ist die Hauptstadt von {{c2::Deutschland}}.;;;;
```

- `number`: `answer` ist die Zahl, mit Dezimalkomma oder Dezimalpunkt.
- `choice`: `options` mit `|` getrennt, `answer` ist der Text der richtigen Option.
- `text`: `answer` enthält die Schreibweisen, mit `|` getrennt.
- `cloze`: Der Lückentext steht in `question`, `answer` bleibt leer.

Als Trennzeichen gehen `Semicolon`, `Comma` und `Tab`. Ohne Kopfzeile wird es
an der ersten Zeile erkannt. Ohne `#columns:` nennt die erste Zeile die
Spalten.

## Die Aktionen

Beide Aktionen sind **nur für Eltern** (die Aufgaben enthalten die Lösungen).
Eine Automation ohne Benutzerkontext darf sie ebenfalls aufrufen.

**`lerntausch.lerntausch_export_tasks`** liefert als Antwort:

```yaml
document: {format: lerntausch.tasks, version: 1, notes: [...]}
csv: "#separator:Semicolon\n..."   # nur bei format: csv
skipped:                           # Aufgaben, die die Regeln verletzen
  - task_id: satz
    reason: "answers[0]: ... has more than 4 words ..."
```

Das exportierte Dokument lässt sich immer wieder importieren. Aufgaben, die
von Hand mit lockereren Regeln angelegt wurden, stehen unter `skipped` mit
dem Grund, damit man sie im Aufgabenformular korrigieren kann.
Cloze-Aufgaben werden als `text`-Notizen exportiert, also mit der fertigen
Frage und derselben Id.

**`lerntausch.lerntausch_import_tasks`** mit `document` (Text), optional
`format` (`json`/`csv`, sonst automatisch erkannt) und `dry_run`:

```yaml
action: lerntausch.lerntausch_import_tasks
data:
  dry_run: true
  document: |
    #separator:Semicolon
    id;type;question;answer
    rechnen-7x8;number;7 · 8 = ?;56
```

Antwort: `{tasks: 1, created: [...], updated: [...], dry_run: true}`. Mit
`dry_run: true` wird nur geprüft und nichts geschrieben. Ohne `dry_run` wird
jede Aufgabe ein Aufgaben-Subentry: Neue werden angelegt, gleiche Ids
aktualisiert, und **nichts wird gelöscht**. Schlägt das anschließende Neuladen
fehl, werden alle Schreibvorgänge zurückgenommen.

## Im Einstellungs-Panel

Auf der Seite **Aufgaben** des LernTausch-Panels gibt es den Block „Aufgaben
austauschen“: alle Aufgaben als JSON oder CSV herunterladen, ein Dokument
einfügen oder eine Datei wählen, **Prüfen** (schreibt nichts) und
**Importieren**. Dahinter stehen die WebSocket-Befehle
`lerntausch/export_tasks` und `lerntausch/import_tasks` (`docs/ws_api.md`),
nur für Eltern.

## Grenzen der ersten Version

- Kein `.apkg`-Import (siehe oben).
- Keine Mehrfachauswahl und keine Lücken, die mehrere Antworten auf einmal
  verlangen. Beides bräuchte eine neue Eingabe in der Karte.

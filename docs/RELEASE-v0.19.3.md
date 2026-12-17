# Release v0.19.3 — Die Übungen lassen sich wieder speichern, „Aufgabe stellen" auch

## Was war los

Beim Speichern einer Übung auf der Seite **Übungen** stand dort:

```
exercise: unknown tasks ['ki-math-261214205525-n01', ...] or children []
```

Die Aufgaben, die die Seite anbot, waren Aufgaben, die der Eintrag nicht mehr
kannte — und die Übung ließ sich deshalb nicht speichern. Auf dem Dashboard
kam dazu beim Knopf **„Aufgabe stellen"** nur `[object Object]` statt dessen,
was wirklich passiert ist.

Es waren zwei Fehler, die sich ergänzten:

**1. Eine Übung behielt Aufgaben, die es nicht mehr gab.** Das Löschen einer
Aufgabe entfernt jeden Verweis auf sie — aus den Regeln, aus den Aufgabensätzen
und aus den Ausnahmen der Kinder. Die **Übungen** waren nicht dabei: Eine Übung
mit fester Aufgabenliste behielt die gelöschten Aufgaben und ließ sich nicht
mehr speichern (die Seite schickt die Aufgaben der Übung mit, das Backend
lehnte sie ab). Dazu kommt: Die Runtime-Kopie einer Übung wurde nicht wie die
der Aufgabensätze bereinigt — sie nannte weiter die Aufgaben, die der Eintrag
nicht mehr kannte. Eine Übung, die keine Aufgabe mehr drawen kann, startet
gar nicht: Und ein Eintrag mit Übung gibt einem Kind **nur** die Aufgaben
seiner Läufe aus — das Kind bekam also gar nichts.

**2. Die Ablehnung kam nicht an.** Home Assistant antwortet auf einen
abgelehnten WebSocket-Befehl mit einem **Objekt** (`code` und `message`), nicht
mit einem Fehler. Die Seite packt das Objekt inzwischen aus (v0.19.2) — aber die
Ablehnung des Angebots war ein `ValueError` aus der Logikschicht, und Home
Assistant **versteckt die Meldung eines unbekannten Fehlers**: Auf der Karte
stand deshalb nur `unknown_error`, ohne ein Wort dazu, was los war. Die Karten
des Dashboards zeigten zudem den Fehler noch selbst als `[object Object]`.

## Was sich ändert

- **Das Löschen einer Aufgabe vergisst sie auch in den Übungen.** Eine Übung
  behält die Aufgaben, die es noch gibt; eine Übung, die keine Aufgabe mehr hat,
  wechselt auf den Filter — sie behält ihren Namen, ihre Quote und ihre
  Belohnung, und das Kind bekommt wieder Aufgaben. Das Löschen meldet die
  betroffenen Übungen in seiner Antwort (`exercises_updated`).
- **Die Übungen werden beim Ableiten bereinigt**, wie die Aufgabensätze: Eine
  Übung, die eine unbekannte Aufgabe nennt, behält die bekannten; eine Übung
  ohne jede bekannte Aufgabe wechselt auf den Filter. Der Lauf des Kindes
  startet wieder — mit einem Hinweis in den Reparatur-Notizen
  (`exercise_task_ids_without_task`).
- **Das Speichern prüft gegen die Aufgaben, die die Seite anbietet.** Die Seite
  zeigt die Aufgaben des Zustands, und das Backend prüft jetzt gegen dieselbe
  Liste: Eine Aufgabe, die der Eintrag nur noch im Zustand hält (eine, die ein
  Kind schon beantwortet hat), ist eine Aufgabe, die die Seite anbietet — sie
  wird nicht mehr als „unbekannt" abgelehnt.
- **Die Ablehnung trägt ihren Text.** Das Angebot und die Antwort melden ihre
  Ablehnung als Service-Fehler (`ServiceValidationError`), den Home Assistant
  dem Browser mitgibt — statt sie als `unknown_error` zu verschlucken.
- **Die Karten des Dashboards zeigen den Fehler im Klartext.** Sie nutzen
  denselben Helfer wie die Seite (`card-model.errorMessage`): kein
  `[object Object]` mehr, sondern der Text, der wirklich dahintersteht.
- **Ein Schreibvorgang reißt den Inhalt nicht mehr entzwei.** Das Panel
  schreibt den Inhalt in mehreren Schritten (eine Aufgabe weg, dann die Sätze,
  dann die Übungen), und Core lädt den Eintrag **sofort** neu: Der Eintrag wäre
  neu aufgesetzt worden, während der Schreibvorgang noch lief, und der neue
  Coordinator hätte einen halb geschriebenen Inhalt gelesen. Das Neuladen
  wartet jetzt einen Schritt im Ereignisloop — der Inhalt ist ganz, wenn der
  Eintrag neu aufgesetzt wird.

## Update

Über den Marketplace aktualisieren, Home Assistant neu starten und den Browser
neu laden. Neben „LernTausch" oben muss **v0.19.3** stehen — steht dort eine
ältere Zahl, zeigt der Browser noch die alte Seite.

## Geprüft

- Echtes Home Assistant 2026.11.0: eine Übung anlegen, eine Aufgabe löschen,
  das Dokument lesen (die Übung nennt nur noch die Aufgaben, die es gibt), die
  Übung so speichern, wie die Seite es tut — und dem Kind eine Aufgabe anbieten.
  Eine Ablehnung kommt als `home_assistant_error` mit ihrem Text an.
- `pytest`, `ruff`, `mypy --strict`, `vitest`, `tsc` und der Build des
  Frontend-Moduls.

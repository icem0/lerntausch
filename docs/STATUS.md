# STATUS

Current state of LernTausch, version `1.4.1`; see `CHANGELOG.md` for what each
release changed and `docs/WORKINGPLAN.md` for the work packages (AP) and their
reasoning. The per-AP notes up to December 2026 (2,400 lines) are archived in
`docs/archive/STATUS-2026-12.md`.

## Conventions

- One topic per change; the history lives in the commits, `CHANGELOG.md` and
  `docs/RELEASE-v*.md` -- not in docstrings.
- Every change is green on: `pytest -q`, `ruff check custom_components tests`,
  `mypy --strict custom_components/lerntausch`, `python scripts/check_version.py`,
  `cd frontend && npm ci && npm run check && npm test && npm run build` (the
  built `lerntausch-cards.js` is committed), and `pytest -q tests/realha`
  against a real Home Assistant (CI job `realha`, 2026.11.0 and 2026.12.2).
- Production Python modules stay at or below 400 lines (`tests/test_line_budget.py`),
  TypeScript files at or below 500.
- A release is a version bump on `main` (all markers, `scripts/check_version.py`)
  plus `docs/RELEASE-v<version>.md`; `.github/workflows/auto-release.yml` runs the
  tests, tags and publishes it, and the Marketplace offers the update.

## Where things stand

- v1.4.1: a write of the panel during a reload reaches the new coordinator (`catch_up` in
  `subentry_reload.py`); before, the page could show the state from before the write.
- v1.4.0: **A way out of the panel on a phone and forms for children and parents.** Where Home
  Assistant hides its sidebar the panel has a top bar (`panel-bar.ts`: menu, back, reload);
  a page opened from the overview gets one history entry (`panel-nav.ts`). Children and
  parents are added and changed in the panel (`panel-people*.ts`, `people_admin.py`,
  `ws_people.py`, admin-only); removing them stays in the integration's settings.
- v1.3.2: the switch `enabled` of an exercise is gone from the panel, the data and the
  rules; stored values are ignored. Only an assignment can be paused.
- v1.3.1 (superseded by v1.3.2): the switch `enabled` of an exercise works: a paused exercise starts no run and
  its open runs expire (`logic/exercise_runs.py`, `logic/wakeups.py`).
- v1.3.0: **One task picker for exercises.** Filters with the list of matches, "every
  match" or single ticks (`panel-exercise-pick.ts`); an exercise can be started from
  ticked tasks or a task set. The assignment alone says who practises; filters from
  before keep the ticks on the sets where they matter (`legacy_sets`,
  `exercise_sets_migration.py`).
- v1.2.2: the children's and the parents' page of the panel have a button to the
  integration's settings page (`SETTINGS_PATH`), where both are edited.
- v1.2.1: **Task ids are optional on import.** A note without `id` takes the id of the
  existing task with the same kind, question and subject, else gets a new id derived
  from its content (`logic/task_exchange_ids.py`); the CSV `id` column is optional.
  Documented in `docs/task-format.md`.
- v1.2.0: **Panel auf dem Handy und neue Aufgabenseite.** Reiter schrumpfen
  nicht mehr ineinander, Tabellen werden unter 720 px zu Karten
  (`panel-style-mobile.ts`, `panel-dom.ts`), die Aufgabenliste hat vier statt
  neun Spalten, und die Vorschau öffnet sich unter der Zeile mit den
  Antwortmöglichkeiten (`options` in `lerntausch/get_config`).
- v1.1.3: **Der allgemeine Dienst `notify.notify` wird nie mehr benutzt.**
  Home Assistant registriert mit der Mobile-App einen allgemeinen Dienst
  `notify.notify`; Home Assistant schickt ihn ohne Ziel an alle angemeldeten
  Push-Geräte. LernTausch bot diesen Dienst im Formular an und hat ein so
  gespeichertes Ziel weitergereicht. Jetzt ist `notify` überall gesperrt:
  nicht im Auswahlfeld, nicht als gespeichertes Ziel, nicht in den
  Zielprüfungen und nicht in der Zustellung für Kinder, Eltern oder Übungen.
  Ein solches Alt-Ziel wird als `notify_target_shared_service: notify`
  gemeldet; die Formulare zeigen dafür „Kein Notify-Ziel". Ohne ein
  ausdrücklich eingetragenes Geräteziel wie `notify.mobile_app_iphone_x`
  wird nichts gesendet -- an niemanden.
- v1.1.2: **Alte Eltern-Subentries bleiben erhalten.** Der in v1.0.2
  entfernte Schalter `notify_enabled` wird beim Lesen eines bestehenden
  `parent`-Subentry ignoriert, statt den ganzen Subentry als unlesbar zu
  verwerfen (`logic/parents.py`). Eltern aus älteren Versionen behalten damit
  Konto, Rolle und Notify-Ziel; neu gespeichert wird der alte Schlüssel nicht
  mehr. Zusätzlich prüfen die Eltern-Ziel-Funktionen den Namen normalisiert
  gegen geteilte Dienste, sodass auch ein direkt gebautes
  `notify.persistent_notification` nie durchrutscht.
- v1.1.1: **Das Auswahl-Feld zeigt das gespeicherte Ziel.** Ein
  gespeichertes Ziel mit dem Zusatz `notify.` erschien im Formular von Kind
  und Elternteil als wäre nichts ausgewählt; LernTausch hat aber an diesen
  Dienst gesendet. Bei einem Elternteil ohne Ziel erschien das Feld leer
  statt „Kein Notify-Ziel". Das Feld (`flow_schemas.py`, `flow_parents.py`)
  zeigt jetzt genau das Ziel, das die Zustellung verwendet. Die gespeicherten
  Ziele und die Regeln für das Senden bleiben unverändert.
- v1.1.0: **Die Benachrichtigungen liegen in einem Paket.** Die sechs Module
  der Benachrichtigungen liegen jetzt unter
  `custom_components/lerntausch/notify/`: Zustellung (`delivery.py`, vorher
  `notify_helper.py`), Notizen (`notes.py`, vorher `notify_notes.py`),
  Übungsnotizen (`exercises.py`, vorher `notify_exercises.py`), Ziele
  (`targets.py`, vorher `notify_targets.py`), Auswahl im Formular
  (`flow.py`, vorher `flow_notify.py`) und Aufräumen beim Start
  (`cleanup.py`, vorher `notify_cleanup.py`). `notify/delivery.py` ist die
  einzige Stelle, die einen Notify-Dienst aufruft. Zwei Tests achten darauf:
  Kein anderes Modul ruft einen Notify-Dienst, und kein Modul schreibt direkt
  in den Seitenleisten-Speicher. Das Verhalten und die Einstellungen ändern
  sich nicht; die bisherigen Tests bleiben unverändert erhalten.
- v1.0.7: **Der Start räumt auf.** Bis v0.30 haben LernTausch-Versionen ihre
  Sidebar-Notizen direkt in den gemeinsamen Store von Home Assistant
  (`persistent_notification`) geschrieben. Dort werden sie gespeichert und
  bei jedem Neustart von jedem Konto eingelesen -- selbst nachdem der Schutz
  von v1.0.5/v1.0.6 das Schreiben neuer Notizen gestoppt hat. v1.0.7 entfernt
  beim Einrichten eines Eintrags die alten Notizen von LernTausch aus dem
  Store anhand ihrer Kennung; Notizen anderer Integrationen bleiben
  unberührt. Die Zustellung ist unverändert: ein Notify-Dienst wird nur
  aufgerufen, wenn ein Subentry ein Ziel benannt hat, und der geteilte Store
  erreicht nie eine Nachricht.
- v1.0.6: **Der Schutz ist jetzt strukturell.** v1.0.5 hat den geteilten
  Store (`persistent_notification`) ausgesperrt; v1.0.6 führt einen
  einzigen Zustellungs-Helfer (`call_notify_service` in `notify_helper.py`)
  ein, der jeden Aufruf als letztes Wort gegen geteilte Dienste prüft --
  kein künftiger Pfad kann den Schutz vergessen. Zwei neue Tests pinnen
  den gesamten Pfad (Kind, Elternteil, Übung) und den genauen Startup-Fall
  des Meldenden.
- v1.0.5: **Keine Nachricht an jeden Account.** Das Notify-Ziel eines
  **Elternteils** wurde gegen die geteilten Dienste geprüft, bevor der Name
  normalisiert war -- die Zustellung rief aber den normalisierten Namen. Ein
  Ziel wie `notify.persistent_notification` kam durch die Prüfung und landete
  im Store von `persistent_notification`, den **jedes** Konto liest (Nachbar,
  Gast, jeder Account ohne Bezug zu LernTausch). Jetzt wird der Zielname
  normalisiert geprüft (`logic/parents.py`), die Zustellung ruft **nie** einen
  geteilten Dienst (`notify_helper.py`, `notify_exercises.py`), das
  Eltern-Formular weist einen geteilten Dienst ab wie das Kind-Formular, und
  ein solches Ziel wird als Reparaturhinweis gemeldet
  (`notify_target_shared_service`).
- v1.0.4: **Zwei Reihenfolgen und ein Filter.** Der zweite Scan (HA-Schicht
  und Karten) fand drei Stellen, an denen die Reihenfolge nicht stimmte: Die
  Belohnungsanfrage hinter `lerntausch.request_reward` wurde **nach** dem
  Zustand notiert – wer in diesem Moment antwortete, fand keine Anfrage, und
  die Ereignisse `lerntausch_reward_granted`/`denied` blieben aus
  (`services_reward.py`); die Reparaturhinweise standen **nach** dem Zustand,
  obwohl der Kommentar im Coordinator das Gegenteil sagt
  (`coordinator.py`); der Sprachfilter der Aufgaben kannte den Fall „Ohne
  Sprache" im Code, bot ihn aber nicht an (`frontend/src/panel-tasks.ts`).
- v1.0.3: **Ein Scan durch die Logik und die Karten.** Sieben Fehler, die nur
  in bestimmten Momenten auffielen: Der Anker einer Klassenstufe wurde gegen
  das **Kalenderjahr** geprüft statt gegen das laufende Schuljahr -- zwischen
  Januar und August zählte sich die Klasse dadurch eine Stufe **herunter**
  (`logic/validation.py::validate_school_year`, jetzt mit dem Tag als
  Parameter). Eine Belohnung, die der Übergang selbst verdient, wurde im
  selben Übergang wieder zurückgenommen (die Gegenaktion lief direkt nach der
  Belohnung), und bei Ablehnung **und** Ablauf lief sie zweimal
  (`logic/reward_transitions.py::reverted_privileges`). Der Anker der
  Klassenstufe stand als ungenutzte Kopie im gespeicherten Dokument
  (`logic/models.py::state_to_json`). Das Karten-Feature zeigte „Versuch 0/3"
  statt des aktuellen Versuchs (`frontend/src/card-feature.ts`), der
  Aufgaben-Export brach in Firefox ab (die Objekt-URL wurde zu früh
  freigegeben, `frontend/src/panel-exchange.ts`), eine unlesbare Datei blieb
  ohne Meldung (`frontend/src/panel.ts`) und die Belohnungsliste trug den
  Klassennamen des Aufgabensatz-Blocks (`frontend/src/panel-rewards-view.ts`).
- v1.0.0: **Stabile Version.** Der Stand von v0.34.0 wird als 1.0.0
  freigegeben: Karten, Panel, WebSocket-API, Konfigurations- und Exportformate
  bleiben unverändert. Die 1.0 markiert, dass LernTausch im Alltag angekommen
  ist -- mit zwei Dashboard-Karten, Panel, Übungen, Belohnungen, ChoreOps,
  Benachrichtigungen und den bisherigen Migrationen.
- v0.34.0: **Feinschliff an Bedienung und Barrierefreiheit der Karten und des
  Panels.** Die Kinderkarte öffnet bei Textaufgaben die Text- statt der
  Zifferntastatur, die Antwort steht direkt unter der Aufgabe statt unten
  hinter Noten und Abzeichen, und Abzeichen tragen einen Namen für
  Screenreader. Die Elternkarte fragt vor „Alle freigeben" einmal nach und
  fasst die Wochenbalken in einer lesbaren Beschreibung zusammen. Im Panel
  sind die Tabs per `aria-controls`/`aria-labelledby` mit der Seite verbunden
  und lassen sich mit den Pfeiltasten wechseln; KI-Generator, Tags und
  Austausch klappen unter die Tabelle, und auf Touch-Geräten erreichen die
  Tabellenknöpfe 44 px.
- v0.33.2: **Abgelaufene Aufgaben werden auch ohne Zuteilung als verpasst
  gespeichert.** Der Weck-Timer und der Dashboard-Abruf räumten offene
  Challenges ohne Zuteilungen vorher nicht auf. Jetzt wird der Ablauf zuerst
  verbucht (`auto_offer.py`), der Status-Sensor meldet `expired` weiterhin,
  und die Karte zeigt den abgelaufenen Zustand statt „Alles erledigt".
- v0.33.1: **Ein doppeltes Notify-Ziel blockiert den Eintrag nicht mehr.**
  Hatten zwei Kinder dasselbe Ziel gespeichert, brach schon das Laden mit
  `ValueError` ab. Jetzt lädt der Eintrag, das Ziel bleibt beim ersten Kind,
  die übrigen bekommen keine Notiz, und ein Reparaturhinweis
  (`child_notify_target_shared`) nennt das Ziel. Das Kind-Formular lehnt ein
  bereits vergebenes Ziel als Formfehler (`notify_target_taken`) ab.
- v0.33.0: **Aktive Zuteilungen liefern die Aufgabe automatisch.** Eine
  Zuteilung mit heutigem Datum im Fenster öffnet ohne Eltern-Button die
  konkrete Aufgabe auf der Kinderkarte (`auto_offer.py`), beim Laden, Speichern,
  nach Antworten/Freigaben und über den Weck-Timer (Fensterbeginn/-ende,
  Wiederholung nach Fehlversuch, Periodengrenzen). Ohne aktive Zuteilung gibt
  es weiterhin keine freien Aufgaben.
- v0.32.0: **Benachrichtigungen bleiben bei der richtigen Person.** Zwei
  Fehler führten dazu, dass Meldungen auch bei Nicht-Beteiligten ankamen: Ein
  Elternteil konnte `persistent_notification` als eigenes Ziel eintragen -- und
  Core zeigt den generischen Hinweis in der Seitenleiste **jedem** Konto, auch
  der Nachbarin, die in LernTausch gar nicht registriert ist. Jetzt blockiert
  der Eltern-Pfad `persistent_notification` (und andere geteilte Dienste) wie
  schon der Kind-Pfad (`logic/parents.py::parent_receives_notes`). Und ein
  Notify-Ziel darf nur noch **einem** Kind gehören: Trug dasselbe Ziel mehrere
  Kinder, sah ein Gerät die Meldungen aller Kinder ohne offene Aufgabe
  (`coordinator_config.py::configured_children` lehnt ein doppelt vergebenes
  Ziel ab).
- v0.31.0: **Benachrichtigungen kommen nur noch bei den Richtigen an.** Zwei
  Fehler zusammen führten dazu, dass **jeder** jede Meldung bekam: Das
  Eltern-Formular speicherte die leere Auswahl des Notify-Feldes wörtlich
  (``"none"``) -- das stand als Text in der Spalte *Benachrichtigung* und ließ
  den Elternteil intern als erreichbar gelten. Und der **generische** Hinweis in
  der Seitenleiste (``persistent_notification``) wurde **immer** erzeugt, sobald
  es etwas zu melden gab; Core zeigt ihn in der Seitenleiste **jedes** Kontos,
  auch das der Kinder. Jetzt gilt: Das Sentinel wird als *kein Ziel* gelesen
  (``logic/parents.py::_parent_target``), auch in Einträgen mit dem alten Wert --
  eine Migration ist nicht nötig. Und der generische Hinweis ist der **letzte
  Ausweg**: Er entsteht nur noch, wenn *kein* Elternteil ein eigenes Ziel hat
  (``logic/parents.py::generic_note_needed``). Die Elternverwaltung zeigt die
  **Wirkung** statt des Schalters (``ws_config_view._parent_view`` sendet
  ``notify_active``): ein Schalter auf *an* ohne Ziel erreicht niemanden, also
  steht die Spalte *Benachrichtigung aktiv* auf *aus*.
- v0.27.0: **Die Klassenstufe is configured and counts up on its own.** The child
  form gained a **Klassenstufe** field (a `NumberSelector` 1..12, `flow_selectors.py`):
  a parent names the class the child is in now, and the subentry stores it with the
  school year it was set for, its **anchor** (`grade`, `grade_school_year`). From the
  anchor the class is raised by one every school year
  (`logic/school.py::class_after_school_year_change`), so one setting follows the child
  through the years at school; `SCHOOL_YEAR_START` moved to `(9, 1)` (1 **September**,
  not 1 August). The **birth year** stays as the fallback -- a child whose settings
  name no class still gets it from the birth year, which is what an entry configured
  before v0.27.0 reads; the **add** step refuses a form naming neither
  (`flow_errors.py::class_required`). `Child.grade_school_year` is a model field of
  its own and **config**, never stored in the state document, so the count-up follows
  `date.today()` and the coordinator needed no change. The **config export** carries
  both keys now -- JSON (`logic/config_document.py`) and CSV (`CSV_COLUMNS`, plus
  `CSV_LEGACY_COLUMNS` accepted when reading) -- and pairs the class of **today** with
  today's anchor, so an import does not count the class up twice. The knob
  `number.grade` and `lerntausch_set_child_grade` keep working as the correction of
  one school year. Frontend unchanged -- die card already showed the class.
- v0.26.0: **Title, school type and tag management.** Optional `title` and `school_type` per task (JSON, schema, CSV, panel); tags may be comma-separated text; the Tasks page has a block to rename, merge and delete tags (`lerntausch/manage_tags`).
- v0.25.0: **Solution hint and tip.** Optional `solution_hint` (how to enter the result) and `tip` (shown on "Give me a tip") per task, in JSON, schema, CSV, panel and child card.
- v0.24.0: **Parent card without single-task button.** "Manage exercises" link instead; exercises are what the child works through.
- v0.23.0: **Reset functions for parents.** A hidden page "Reset values …" (link next to
  the settings link of the panel) resets the grade of one subject or all values of one
  child (`lerntausch/reset_values`, `logic/resets.py`); both ask first, the whole child
  asks for its name. Restarting a running exercise keeps its button on the exercises
  page, now with a question.
- v0.22.5: **Jedes Elternkonto darf freigeben.** Das Genehmiger-Feld in den
  Optionen und der Panel-Abschnitt „Freigabeberechtigte Konten“ sind entfernt.
  Die Elternrechte werden aus den `parent`-Subentries abgeleitet; alte
  `approvers`-Optionen laden sicher und werden verworfen.
- v0.22.4: **Clearer button wording.** The parent card's "Offer a challenge" is now "Start next task" (disabled while a task is open).
- v0.22.3: **Documentation.** README rewritten in English with a clear description and
  install steps; new task format reference `docs/task-format.md` with a JSON Schema
  (`docs/tasks.schema.json`) and a complete example (`docs/beispiele/tasks-complete.json`);
  screenshots re-made in dark mode with an English UI.
- v0.22.2: **Kind ohne Notify-Ziel anlegen, Schulart Grundschule.** Das
  Notify-Auswahlfeld im Kind-Formular hat „Kein Notify-Ziel“ jetzt als erste
  und vorausgewählte Option, sodass das Hinzufügen eines Kindes ohne
  Benachrichtigungsziel direkt funktioniert (`flow_notify.py`,
  `flow_selectors.py`). Die Schulart **Grundschule** (Klassen 1 bis 4) kommt
  in Modell, Katalog, Filtern, Übersetzungen und Frontend dazu
  (`logic/school.py`, `logic/catalog.py`, `card-school.ts`).
- v0.22.1: **Mindestnote einer Zuteilung speichert wirklich, Standard 3.**
  Das Auswahlfeld „Bestanden ab Note“ im Zuteilungsformular verwarf sein
  `change`-Ereignis, weil `passGrade` fälschlich als reines Tippfeld behandelt
  wurde; beim Speichern ging die alte Note zurück an den Server. Jetzt wird
  die Auswahl übernommen (`frontend/src/panel-assignments.ts`). Der Standard
  für neue Zuteilungen ist in Backend (`DEFAULT_PASS_GRADE`) und Frontend
  einheitlich **3**.
- v0.22.0: **The Panel is easy to read now (AP102).** The Look of the Panel is
  one Stylesheet of its own, der Panel uses the **design tokens** of the two
  Cards of the Dashboard (same Radius, same touch targets, same Colours —
  `frontend/src/panel-style.ts`). A Checkbox is a **Tick Box of 20px**
  (outlined when off, filled in the Colour of the Theme when on) with its
  Label beside it — die wide Field of the Toolbar reaches it not more; at a
  Screen that gets touched the Box becomes 26px. Die Tables are tinted
  alternate, the Row under the Pointer is highlighted and the Columns of
  Ticks and Numbers (`class="pick"`, `class="number"`) are narrow and centered;
  „On“/„Off“ are `class="flag yes|no"`. The Form you are filling in is a Card
  with an accent Border, the Question before a Deleting a Card with an error
  Border. No Command, no Field and no Action changed.
- v0.21.0: **Zuteilungen und Noten (v0.20.0).** Die Übung trägt nur noch die
  Aufgaben (`count`); wer sie bekommt, wie lange, wofür und ab welcher Note
  sie bestanden ist, steht in einer **Zuteilung** (`logic/assignments.py`,
  Subentry-Typ `assignment`, Präfix `zuteilung-`, Kommandos
  `lerntausch/save_assignment` und `lerntausch/delete_assignment`, Seite
  „Zuteilungen“ im Panel). Jede abgeschlossene Runne bekommt eine **Note 1..6**
  (`logic/grades.py`: >= 90 % ist 1, >= 70 % 2, >= 50 % 3, >= 40 % 4,
  >= 20 % 5, sonst 6; nur beantwortete Aufgaben zählen); bestanden ist, wenn
  die Note <= der Mindestnote (`pass_grade`) der Zuteilung ist. Die
  **Fach-Note** ist der Durchschnitt der letzten N abgeschlossenen Läufe
  (Option `grade_window`, Standard 10, leer = alle) und steht auf der
  Kindkarte; eine bessere Note leuchtet auf. Die Aufgaben werden **live**
  gezogen (`exercise_runs.add_next_task`). Alte Übungen mit `required`,
  `reward`, `all_children`, `child_ids`, `start_date` oder `end_date` werden
  beim Update in Zuteilungen umgewandelt (`reward_migration.py`,
  `entry.data.reward_version = 3`).
- v0.20.0: **AP101 — alle Eltern entscheiden in ihrem eigenen Namen.** Auf der
  Belohnungsseite gibt es keine Genehmiger-Eingabe mehr; eine Zuordnung speichert
  nur ChoreOps-Instanz und ChoreOps-Konto des Kindes. Alte Zuordnungen mit
  `approver_name`/`parent_approvers` laden weiter (die Legacy-Schluessel werden
  gelesen und verworfen). Der ChoreOps-Aufruf nennt den Namen des entscheidenden
  Home-Assistant-Kontos (Fallback `LernTausch`), und die Pending-Approval-Anfrage
  geht an alle Elternziele; die `approval`-Note erscheint nur bei tatsaechlich
  wartenden Antworten oder Reparatur-Hinweisen.
- v0.19.5: **Die echte Ursache von „unknown tasks“.** Eine Filter-Übung trug die
  Aufgabenliste aus der Zeit mit festen Aufgaben unsichtbar weiter (das Formular
  leerte sie beim Umschalten nicht, das Backend speicherte sie mit, und
  `reconcile_exercises` bereinigt nur feste Übungen). Waren die Aufgaben gelöscht,
  lehnte jedes Speichern ab. Jetzt hat eine Filter-Übung keine Aufgabenliste
  (`logic/exercises._source_count`, Panel `exerciseFields`).
- v0.19.4: **Übungen speichern, zweiter Anlauf.** `exercise_admin._check_refs`
  kennt eine Aufgabe, wenn der Eintrag sie konfiguriert **oder** der Zustand sie
  hält (vorher nur eins von beiden), und `LernTauschCoordinator.async_update`
  zeigt den rohen Store-Zustand nicht mehr, während die Eltern angewendet werden.
- v0.19.3: **Die Übungen lassen sich wieder speichern, „Aufgabe stellen" auch.**
  Das Löschen einer Aufgabe vergaß sie auch in den Übungen (`task_admin._forget_in_exercises`):
  Eine Übung behielt die gelöschten Aufgaben und wurde beim Speichern mit
  „unknown tasks [...]" abgelehnt. Die Runtime-Kopie einer Übung wird jetzt
  beim Ableiten bereinigt wie die der Aufgabensätze
  (`logic/exercises.reconcile_exercises`): Sie nennt nur noch Aufgaben, die der
  Eintrag kennt, und eine Übung ohne Aufgabe wechselt auf den Filter — sonst
  startet kein Lauf, und ein Eintrag mit Übung gibt einem Kind nur die Aufgaben
  seiner Läufe. Das Speichern prüft gegen die Aufgaben des Zustands
  (`exercise_admin._check_refs`) — dieselbe Liste, die die Seite anbietet. Die
  Ablehnung des Angebots trägt ihren Text (`ServiceValidationError` statt
  `ValueError`), und die Karten zeigen Fehler im Klartext
  (`ui/base-element.ts` nutzt `card-model.errorMessage`). Das Neuladen nach
  einem Schreibvorgang wartet einen Schritt im Ereignisloop
  (`subentry_reload._schedule_reload`): Core setzt den Eintrag sonst neu auf,
  während der Inhalt noch halb geschrieben ist. Echtes Home Assistant:
  `tests/realha/scenario_content.py`.
- v0.19.2: **Die Seite „Übungen" speichert wieder.** Ein Schreibvorgang des
  Panels lädt den Config-Eintrag neu (der Fortschritts-Sensor einer neuen Übung
  braucht eine neue Entität) — und in der Lücke, die das Neuladen lässt, war der
  Eintrag nicht mehr erreichbar: Das Panel liest das Dokument direkt nach dem
  Schreiben, und genau dieses Lesen wurde mit „no LernTausch entry is set up on
  this Home Assistant" abgelehnt (auf der Seite stand davon nur „[object
  Object]"). Der Coordinator des neu ladenden Eintrags wartet jetzt in einer
  Ablage (`const.RELOADING_KEY`), die Auflösung findet ihn dort
  (`services_target.resolve_entry`), und das Setup des neu geladenen Eintrags
  leert die Ablage. Dazu zeigt die Seite Fehler jetzt im Klartext: Home Assistant
  antwortet auf einen abgelehnten Befehl mit einem Objekt (`{code, message}`),
  das `card-model.errorMessage` vorher als „[object Object]" darstellte. Echtes
  Home Assistant: `tests/realha/scenario_content.py`.
- v0.19.2: **AP100** - several approvers per child: the rewards page shows one approver row per parent account (`choreops_approvers.parent_account_choices` hands out the accounts **with their ids**, `ws_config_view._link_view` shows `parent_approvers`), and `lerntausch/save_choreops_child` writes them (`reward_children.py`, split off `reward_links.py` for the 400-line budget). `normalise_choreops_link_data` keeps the table as a **mapping** - as a tuple of pairs it was stored as a JSON list and could not be read back. The *Configure* form still writes only the mapping's own approver; a call without the key keeps the stored table.
- v0.19.1: **AP99** - the "Jetzt verbinden" button of the rewards page focuses the children's form and rings it for a moment, because scrolling alone was invisible on a tall screen (`panel-rewards.ts` `mark()`, `#rw-children` is `tabindex="-1"`, `panel-style.ts` `rw-jump`); **AP97** - the module registers idempotently (`frontend/src/registration.ts`: `defineOnce`, `upsertEntry`, `pruneEntries`), so an older module's copy cannot break the element registration or litter the card picker; **AP98** - the approver lists of the *Configure* form come from this Home Assistant's parent accounts (`flow_approvers.parent_names` into `choreops_catalog(..., extra_approvers=...)`), which is the same answer v0.18.6/v0.18.7 shipped for the panel's rewards page.
- v0.18.5: both cards answer `getEntitySuggestion` (`dashboard/entity-suggestions.ts`), so "Add card → by entity" offers them under "Community" next to foreign suggestions such as Bubble Card.
- v0.18.6: the integration page offers only child, parent and task subentries (rules, ChoreOps mappings/rewards live on the panel; an existing device action stays editable). The ChoreOps approver is free text with suggestions (`choreops_approvers.py`; ChoreOps publishes no approver entity). Repair notes read as sentences (`panel-strings-notes.ts`). `known_privileges` counts reward_def names, so `choreops_reward_privilege_unknown` no longer fires for v0.17 rewards.
- v0.19.0: the integration page lists children and parents only. Tasks, task sets, exercises and rewards are no subentries any more: they are stored in the entry's data under `content` (`content_store.py`, migrated on setup). `subentries_of()` reads both, `SubentryWriter` writes both with the same rollback. Real-HA scenario `tests/realha/scenario_content.py`.
- v0.18.7: the parents the approver field suggests are also buttons next to it (a datalist is hardly visible in the HA app), the only suggestion is filled in, and the panel heading shows its version (cache check).
- v0.18.4: child card editor (`dashboard/child-card-editor.ts`) lists the children by
  name, empty `child_entity` = automatic (logged-in child, or the only child); the card
  says what is missing instead of "all done"; docs use entity ids with the entry name.
- v0.18.3: exercise notifications (`notify_exercises.py`, matrix row `exercise`; child
  note with name and counts, parent note generic).
- v0.18.2: notifications follow `hass.config.language` (`texts.py`, texts in
  `translations/*.json` under `exceptions.notify_*`; de/en, fallback en).
- v0.18.1: a progress sensor per child and exercise (`exercise_sensors.py`, state = status
  of the newest run, attributes `PROGRESS_FIELDS` of `logic/exercise_progress.py`) and bus
  events `lerntausch_exercise_started|passed|failed|expired` (`exercise_events.py`).
  Own exercise notifications were left out on purpose: the notification texts are being
  localised in another thread; automations use the events meanwhile.
- v0.18.0: **the dashboard is new.** Two cards instead of one: `custom:lerntausch-child-card`
  and `custom:lerntausch-parent-card`; the old type stays as an alias (AP92). The
  frontend is **Lit** (`frontend/src/ui/`, `child-card/`, `parent-card/`), the
  tests run against a real DOM (AP89). The gamification lives on the child
  (`logic/points.py`, `logic/badges.py`, `logic/scoring.py`): points, level, day
  streak and badges; the points come **after** the approval (Q24) and travel in
  the WebSocket view, never in an entity attribute (Q25). One command for both
  cards: `lerntausch/get_dashboard` (`ws_dashboard.py`, `ws_dashboard_view.py`,
  AP88). The card knows all nine states of the rotation now -- including
  `awaiting_approval` and `denied`, which the old card could not show (B3).
  The plan of the whole rework is `docs/WORKINGPLAN.md` §16. The cards were
  checked in a **real Home Assistant** (2026.11.0) -- that test found four
  bugs no unit test could see (a dead child form on a fresh installation, the
  score lost on every restart, the school type as a key, the week bars green
  on empty days); the setup is in `tests/frontend-e2e/`.
- v0.17.1: recurring exercises `daily`/`weekly`/`monthly` (`logic/exercise_periods.py`:
  `period_weekday`, `period_day`, `period_time`, local time) and `start_date`/`end_date`;
  an open run whose period or dates ran out expires (`expired`, not failed) on the
  next sync; 30 finished runs kept per child and exercise; panel shows the history.
  Next: v0.17.2 card progress, sensors, events, notifications, statistics.
- v0.17.0: **exercises and rewards without tasks.** A reward is a `reward_def`
  subentry (`belohnung:<name>`, `reward_links.py`); an exercise (`exercise`
  subentry, `logic/exercises.py`) draws X tasks by filter or fixed list and is
  passed with Y right first tries (`logic/exercise_runs.py`, runs in the store as
  `exercise_runs`; `logic/exercise_flow.py` hooks into `workflow.py`). With at least
  one exercise a child only gets tasks of its open run. Panel tab "Übungen"
  (`panel-exercises*.ts`, `ws_exercises.py`, `exercise_admin.py`). One-time
  migration `reward_migration.py` (`entry.data.reward_version = 2`): rules become
  reward + exercise. Next: v0.17.1 periods (daily/weekly/monthly), history,
  v0.17.2 card progress, sensors, events, notifications.
- v0.16.0: **only task sets assign tasks.** A child gets the tasks of the enabled
  sets that tick it (`all_children`/`child_ids`), minus its exceptions
  (`blocked_task_ids`); `match_grade` per set; `generate_math` per child
  (`child_plan.py`, `lerntausch/save_child_plan`). One-time migration
  (`assignment_migration.py`, `entry.data.assignment_version = 2`): tasks in no set
  go to "Allgemein", child filters become exceptions; the filter fields left the
  child form (`flow_filters.py` removed). New tasks always land in a set. The panel
  shows a table sets x children. Next (v0.17.0): rewards without tasks, an
  "Übungen" page (tasks/sets, child, period, success rate on the first try, reward,
  once or recurring).
- v0.15.0: the panel's **Belohnungen** page (`panel-rewards*.ts`, `reward_links.py`,
  `ws_rewards.py`) makes a reward in one form (tasks, confirmation, ChoreOps reward)
  and connects each child to its ChoreOps user and approver (`choreops_link` without
  a privilege/reward pair). Rewards now fire for **every** solved task
  (`solved_pairs`), and a ChoreOps reward is granted with `approve_reward` alone.
- v0.14.1: a calculation the generator built at runtime (`math:g…`) shows the Fach
  Mathematik on the task page and can be deleted there like any other task
  (`task_admin.py` drops it from the stored state with its challenges and results).
- v0.14.0 adds **task sets** (`task_set` subentries, `logic/task_sets.py`): who gets
  which task (a task in sets only reaches the children of one of its enabled sets),
  deleting tasks and keeping the sets from the panel (`task_admin.py`, `ws_task_sets.py`).
- Work packages AP01-AP84 are done; AP20 is complete since v0.13.0 -- and
  since v0.18.0 the parent card is its **own** card
  (`custom:lerntausch-parent-card`) with the open approvals and the state of
  every child; the switches `show_approvals`/`show_statistics` are gone.
- The newest packages, AP82-AP84 of
  `docs/WORKINGPLAN.md` §15, give tasks a picture, generate tasks through a Home
  Assistant AI Task entity (Ollama and others) and add a language per task.
- Before that: AP01-AP81, including the second review AP64-AP74 of
  `docs/WORKINGPLAN.md` §14 (one entry and one store, entity rights, time zone,
  wake-up timer, real-Home-Assistant tests, CI care, pinned release actions,
  bundled saves, number parsing, slimmer docstrings, this file).
- Distribution: Marketplace custom integration with the bundled card and config
  panel; Home Assistant 2026.11 or newer.
- Storage: key `lerntausch.data`, version `1`; one config entry
  (`single_config_entry`), writes bundled with `Store.async_delay_save` (10 s).
- Timestamps carry the offset of the Home Assistant time zone; naive values of
  older documents are read as local time.
- Dashboard: the two bundled cards (`lerntausch-child-card`,
  `lerntausch-parent-card`), the config panel and a **card feature**
  (`custom:lerntausch-progress`) that shows the progress of a child in the
  tile card of Home Assistant and in a Mushroom card.

## Open points

- **The panel's markup is still strings**: the element is a Lit element
  (AP93b) and the page renderers stay the pure string functions they were --
  the port of the ~2500 lines of markup to Lit templates is not done.
- **The points are not in the card feature**: the feature reads only
  `hass.states`, and the points live in the rights-filtered view (Q25). A
  Mushroom card therefore shows the phase, not the level.
- **AP68 follow-up**: `tests/ha/conftest.py` (the core shim, a recorded deviation
  from the line budget) can shrink now that `tests/realha` covers setup, flows,
  entities, rights, timer and unload on a real core.
- **AP82-AP84 follow-ups** (§15.3): more interface languages on request, pictures
  embedded in the export, pictures as attachments for the generator.
- **AP73 follow-up**: about 500 work-package references remain inside sentences
  of Python docstrings (the tagged parentheticals and leading markers are gone),
  and about 200 in the TypeScript sources.

## Recorded deviations

- `tests/ha/conftest.py` mirrors the Home Assistant core and may exceed the
  400-line budget. Its simplifications (object-id base from the translation key,
  no `ConfigEntryState` bookkeeping, writes of `async_delay_save` land at once)
  are documented in its module docstring.

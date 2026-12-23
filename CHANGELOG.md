# Changelog

Alle nennenswerten Änderungen an LernTausch. Format nach
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionen nach
[Semantic Versioning](https://semver.org/lang/de/). Die ausführlichen Notizen jeder
Version stehen in `docs/RELEASE-v<version>.md` und auf der
[Release-Seite](https://github.com/icem0/lerntausch/releases).

## [1.4.1] - 2026-12-23

### Behoben

- **Schnelles Speichern hintereinander:** Das Panel konnte danach einen alten Stand zeigen,
  zum Beispiel ohne die eben gespeicherte Zuteilung.

## [1.4.0] - 2026-12-23

### Neu

- **Kinder und Eltern direkt im Panel:** „Kind hinzufügen“, „Elternteil hinzufügen“ und
  „Bearbeiten“ an jedem Eintrag. Das geht mit einem Administratorkonto.
- **Leiste oben auf dem Handy:** Menü von Home Assistant, Zurück, Neu laden. Sie bleibt
  beim Scrollen sichtbar.

### Geändert

- Die Zurück-Taste des Handys führt von einem Bereich zur Übersicht statt aus LernTausch hinaus.
- Auf dem Handy beginnt jeder Bereich gleich mit seinem Inhalt.
- Die Elternliste zeigt den Namen des Kontos statt seiner Id.

### Behoben

- In der mobilen Ansicht kam man aus LernTausch nicht mehr zurück zu Home Assistant.

## [1.3.2] - 2026-12-22

### Entfernt

- **Der Schalter „Aktiv“ an einer Übung ist weg.** Übungen, die dort als „pausiert“
  standen, laufen weiter wie vor v1.3.1. Pausieren geht nur noch je Kind an der
  Zuteilung.

## [1.3.1] - 2026-12-22

### Behoben

- **Der Schalter „Aktiv“ an einer Übung wirkt jetzt.** Bisher lief eine pausierte
  Übung einfach weiter. Jetzt pausiert sie für alle Kinder; eine laufende Runde
  verfällt, ohne als „nicht bestanden“ zu zählen.

## [1.3.0] - 2026-12-22

### Neu

- **Aufgaben für Übungen auswählen:** Filter und Trefferliste in einem Formular.
  „Alle Treffer“ oder „Einzeln auswählen“ mit Suche, dazu ein Satz, der sagt, ob die
  Aufgaben für eine Runde reichen.
- **„Übung daraus erstellen“** bei angehakten Aufgaben und bei jedem Aufgabensatz.
- **„Speichern und Kind zuteilen“** öffnet direkt die Zuteilung.

### Geändert

- **Nur noch die Zuteilung bestimmt, welches Kind übt.** Ein Aufgabensatz ist ein
  Ordner. Bestehende Übungen geben beim Update keinem Kind mehr Aufgaben: Wo die
  Häkchen an den Sätzen einen Unterschied machen, gelten sie weiter, bis die Übung
  neu gespeichert wird.

## [1.2.2] - 2026-12-22

### Neu

- **Direkt zu Kindern und Eltern.** Die Seiten „Kinder“ und „Elternteile“ haben
  jetzt einen Knopf, der die Einstellungsseite von LernTausch in Home Assistant
  öffnet, auf der beide bearbeitet werden. Der Link oben auf der Seite sagt nun
  ebenfalls, dass man dort bearbeiten kann.

## [1.2.1] - 2026-12-22

### Changed

- **The `id` of a task is optional on import.** A note without `id` (missing,
  `null` or empty; in CSV the column may be left out) no longer needs a unique
  id invented by the author. The import compares it with the tasks that exist:
  same kind and question (case and accents ignored) and no contradicting
  subject means the same task, which is **updated** under its existing id.
  Otherwise the note gets a **new id derived from its content**, so importing a
  file twice never creates duplicates. A given id behaves as before (known:
  update, unknown: taken over).

### Documentation

- README rewritten in English; new task format reference `docs/task-format.md`
  with a JSON Schema (`docs/tasks.schema.json`) and a complete example
  (`docs/beispiele/tasks-complete.json`).

## [1.2.0] - 2026-12-22

### Neu

- **Vorschau direkt an jeder Aufgabe.** Sie öffnet sich unter der Zeile statt
  oben auf der Seite und zeigt bei Auswahlaufgaben die Antwortmöglichkeiten so,
  wie das Kind sie sieht. Daneben stehen Lösungshinweis, Tipp, Kennung und Bild
  nur für Eltern.
- **Hinweis auf Aufgaben ohne Satz** mit einem Knopf, der genau diese zeigt.

### Geändert

- **Übersichtlichere Aufgabenseite.** Die Aufgaben stehen oben, die Tabelle hat
  vier statt neun Spalten, seltene Filter, Aufgabensätze und Werkzeuge sind
  eingeklappt. Aufgeklappte Bereiche bleiben nach dem Speichern offen, und die
  Seite verschwindet beim Neuladen nicht mehr kurz.

### Behoben

- **Überlappende Texte auf dem Handy.** Die Reiter des Panels wurden auf
  schmalen Bildschirmen zusammengedrückt, bis die Namen übereinanderlagen. Die
  Leiste lässt sich jetzt seitlich wischen.
- **Schaltflächen außerhalb des Bildschirms.** Tabellen werden auf dem Handy zu
  Karten; alle Schaltflächen sind sichtbar und groß genug zum Antippen.

## [1.1.3] - 2026-12-22

### Behoben

- **Der allgemeine Dienst `notify.notify` wird nie mehr angesprochen.**
  Home Assistant legt mit der Mobile-App den allgemeinen Dienst `notify.notify`
  an; ohne Ziel schickt er eine Nachricht an **alle** angemeldeten
  Push-Geräte. LernTausch bot ihn im Notify-Ziel-Auswahlfeld an, nahm ihn als
  gespeichertes Ziel an und rief ihn dann für Kinder, Eltern und Übungen auf.
  `notify` gilt jetzt als geteilter/broadcastender Dienst: Er wird nicht mehr
  angeboten, von Formular und Zielprüfung abgelehnt, bei alten Einträgen als
  Reparaturhinweis gemeldet und an jeder Zustellungsgrenze verworfen. Ein
  gespeichertes Alt-Ziel zeigt im Formular „Kein Notify-Ziel“; gesendet wird
  nur noch an ein ausdrücklich eingetragenes, gerätespezifisches Ziel wie
  `notify.mobile_app_iphone_x`. Ohne Ziel geht weiterhin nichts hinaus.

## [1.1.2] - 2026-12-22

### Behoben

- **Alte Eltern-Einträge bleiben lesbar.** Version v1.0.2 hatte den Schalter
  `notify_enabled` entfernt und angekündigt, bestehende Eltern-Subentries
  würden ihn beim Neuladen einfach ignorieren. Tatsächlich lehnte die Prüfung
  unbekannte Schlüssel ab: Ein Elternteil aus einer älteren Version wurde beim
  Start als unlesbar verworfen, verlor seine Elternrechte und bekam auch mit
  eingetragenem Notify-Ziel keine Nachricht. Der alte Schlüssel wird jetzt
  gelesen und ignoriert; neu gespeichert wird er nicht mehr, und ob
  benachrichtigt wird, entscheidet weiterhin allein das eingetragene Ziel.
- **Geteilte Dienste werden auch bei direkt gebauten Eltern-Zielen erkannt.**
  `parent_receives_notes`, `parent_notify_targets` und
  `parent_shared_target_notes` prüfen den Zielnamen jetzt normalisiert
  (optionales `notify.`), so wie es die Zustellung auch tut. Ein Ziel wie
  `notify.persistent_notification` wird dadurch nie als erreichbares Ziel
  behandelt oder still durchgelassen, sondern als geteilter Dienst gemeldet.

## [1.1.1] - 2026-12-21

### Behoben

- **Das Auswahl-Feld „Notify-Ziel" zeigt das gespeicherte Ziel.** Ein
  gespeichertes Ziel mit dem Zusatz `notify.` (zum Beispiel
  `notify.mobile_app_ada`) erschien im Formular von Kind und Elternteil als
  wäre nichts ausgewählt, weil die Auswahl den Dienst nur ohne diesen Zusatz
  anbietet. LernTausch hat trotzdem an diesen Dienst gesendet. Bei einem
  Elternteil ohne Ziel erschien das Feld leer statt „Kein Notify-Ziel". Das
  Feld zeigt jetzt genau das Ziel, das LernTausch verwendet. Die
  gespeicherten Ziele und die Regeln für das Senden bleiben unverändert.

## [1.1.0] - 2026-12-21

### Geändert

- **Die Benachrichtigungen liegen in einem Paket.** Die sechs Module der
  Benachrichtigungen liegen jetzt unter `custom_components/lerntausch/notify/`
  (`delivery.py`, `notes.py`, `exercises.py`, `targets.py`, `flow.py`,
  `cleanup.py`). `notify/delivery.py` ist die einzige Stelle, die einen
  Notify-Dienst aufruft. Zwei neue Tests achten dauerhaft darauf: Kein anderes
  Modul ruft einen Notify-Dienst, und kein Modul schreibt direkt in den
  Seitenleisten-Speicher. Das Verhalten und die Einstellungen ändern sich
  nicht; die bisherigen Tests bleiben unverändert erhalten.

## [1.0.7] - 2026-12-21

### Geändert

- **Der Start räumt auf.** Versionen bis v0.30 haben ihre Sidebar-Notizen
  direkt in den gemeinsamen Store von Home Assistant geschrieben
  (`persistent_notification`). Dort werden sie gespeichert und bei jedem
  Neustart von jedem Konto eingelesen, selbst nachdem der Schutz von
  v1.0.5/v1.0.6 das Schreiben neuer Notizen gestoppt hat. v1.0.7 entfernt
  beim Einrichten eines Eintrags die alten Notizen von LernTausch aus dem
  Store anhand ihrer Kennung (`lerntausch_<Eintrag>_<Art>`); Notizen anderer
  Integrationen bleiben unberührt. Die Zustellung selbst ist unverändert: ein
  Notify-Dienst wird nur aufgerufen, wenn ein Subentry ein Ziel benannt hat,
  und der geteilte Store erreicht nie eine Nachricht.

### Neu

- `custom_components/lerntausch/notify_cleanup.py`: entfernt die
  Sidebar-Notizen älterer LernTausch-Versionen beim Einrichten des Eintrags;
  zwei Tests pinnen das Verhalten.

## [1.0.6] - 2026-12-21

### Behoben

- **Keine Nachricht an jeden Account.** Das Notify-Ziel eines **Elternteils**
  wurde gegen die geteilten Dienste geprüft, bevor der Name normalisiert war –
  die Zustellung rief aber den normalisierten Namen. Ein Ziel wie
  `notify.persistent_notification` kam thus durch die Prüfung und landete im
  Store von `persistent_notification`, den **jedes** Konto liest: Nachbar,
  Gast und jeder Account ohne Bezug zu LernTausch. Das Ziel wird jetzt
  normalisiert geprüft, die Zustellung ruft **nie** einen geteilten Dienst
  (auch nicht bei einem Kind oder einer Übung), und das Eltern-Formular weist
  einen geteilten Dienst ab wie das Kind-Formular. Ein solches Ziel wird als
  Reparaturhinweis gemeldet (`notify_target_shared_service`).

## [1.0.4] - 2026-12-21

### Behoben

- **Eine Belohnungsanfrage war zu spät notiert.** Die Anfrage hinter
  `lerntausch.request_reward` wurde erst nach dem Zustand notiert – wer in
  diesem Moment antwortete, fand keine Anfrage, und die Ereignisse
  `lerntausch_reward_granted` und `lerntausch_reward_denied` blieben aus.
  Eine Automatisierung, die darauf wartet, lief nie. Die Anfrage steht jetzt
  vor dem Zustand.
- **Die Reparaturhinweise kamen nach dem Zustand.** Der Coordinator
  veröffentlichte den Zustand, bevor die Hinweise der Übergabe standen –
  der Kommentar im Code sagte das Gegenteil. Jetzt stehen die Hinweise da,
  wenn der Zustand gemeldet wird.

### Geändert

- **Der Sprachfilter der Aufgaben kennt „Ohne Sprache".** Der Fall stand im
  Code und der Text in den Übersetzungen, angeboten wurde er nie. Jetzt
  filtert die Liste in einer gemischten Liste auch die Aufgaben ohne
  Sprache heraus.

## [1.0.3] - 2026-12-21

### Behoben

- **Die Klassenstufe zählte sich zwischen Januar und August herunter.** Der
  Anker einer Klassenstufe (das Schuljahr, in dem sie eingestellt wurde) wurde
  gegen das laufende Schuljahr geprüft – vorher gegen das Kalenderjahr. Am
  15. März 2026 läuft aber das Schuljahr 2025/26: Ein Anker auf 2026 benannte
  ein Schuljahr, das noch nicht begonnen hatte, und die Klasse wurde dadurch
  eine Stufe **nach unten** gezählt. Jetzt muss der Anker ein Schuljahr
  nennen, das bereits begonnen hat.
- **Eine Belohnung wurde im selben Moment wieder zurückgenommen.** Löste ein
  Kind eine Aufgabe und lief im selben Übergang die Frist einer zweiten Aufgabe
  derselben Regel ab, lief erst die Belohnung und sofort danach die
  Gegenaktion – das Licht ging an und im gleichen Moment wieder aus. Eine
  Belohnung, die der Übergang selbst verdient, bleibt jetzt stehen. Kamen
  Ablehnung und Ablauf zusammen, lief die Gegenaktion außerdem zweimal; sie
  läuft jetzt einmal je Privileg.
- **Die Tile-Karte zeigte „Versuch 0/3".** Das Karten-Feature zeigte die
  verbrauchten Versuche, die Kindkarte den aktuellen. Beide zeigen jetzt den
  Versuch, in dem das Kind ist.

### Geändert

- **Der Export der Aufgaben landet jetzt immer an.** Die Adresse der Datei
  wurde im selben Moment freigegeben, in dem der Download ausgelöst wurde –
  in Firefox brach der Download dadurch ab, während das Panel den Erfolg
  meldete. Der Link liegt jetzt während des Klicks im Dokument, die Adresse
  wird danach freigegeben.
- **Eine unlesbare Datei wird gemeldet.** Scheiterte das Lesen der beim Import
  ausgewählten Datei, blieb der Bereich leer und ohne Hinweis; der Fehler
  steht jetzt dort.
- **Die Belohnungsliste hat einen eigenen Klassennamen.** Das Panel zeichnet
  den Block der Aufgabensätze allein neu und findet ihn über seinen
  Klassennamen – die Belohnungsliste trug denselben und konnte dabei
  überschrieben werden.
- **Der Anker der Klassenstufe steht nicht mehr im gespeicherten Dokument.**
  Er gehört zur Konfiguration des Kindes; das gespeicherte Dokument führte
  nur eine ungelesene Kopie.

## [1.0.2] - 2026-12-20

### Geändert

- **Kein überflüssiger Schalter mehr bei den Eltern.** Der Schalter
  „Benachrichtigung ein/aus" bei den Elterneinstellungen entfällt – er hatte
  keine Bedeutung. Ob ein Elternteil eine Benachrichtigung bekommt, entscheidet
  allein das eingetragene Notify-Ziel: Ziel eingetragen, Benachrichtigung geht
  raus; kein Ziel, keine Benachrichtigung. Einfach so.

## [1.0.1] - 2026-12-20

### Geändert

- **Benachrichtigungen nur noch bei den Richtigen.** Der generische
  ``persistent_notification``-Hinweis in der Seitenleiste entfällt komplett –
  er war in der Seitenleiste jedes Kontos sichtbar, auch Kinder und
  unbeteiligte User. Ein Kind bekommt Notes nur über den unter den
  Kindereinstellungen eingestellten Notify-Dienst, ein Elternteil nur über sein
  eigenes eingestelltes Ziel. Ohne Ziel keine Note, lieber gar keine Nachricht
  als eine an alle.

## [1.0.0] - 2026-12-20

### Geändert

- **LernTausch ist 1.0.** Die Version 1.0.0 gibt den Stand von 0.34.0 als
  stabile Version frei. Karten, Panel, Befehle, Konfigurations- und
  Exportformate bleiben unverändert; bestehende Einträge und Automationen
  laufen ohne Anpassung weiter.

## [0.34.0] - 2026-12-20

### Geändert

- **Kinderkarte: die richtige Tastatur und näheres Feedback.** Bei kurzen
  Textantworten (`vocab`) öffnet das Eingabefeld jetzt die Texttastatur statt
  der Zifferntastatur; Rechenaufgaben behalten die Zifferntastatur. Das Urteil
  („Richtig!"/„Leider falsch.") steht direkt unter der Aufgabe statt unten
  hinter Noten und Abzeichen, und Abzeichen bekommen einen Namen für
  Screenreader. Der doppelte Hinweis „Keine offene Aufgabe." neben einem
  echten Zustand (wartet auf Freigabe, gesperrt, abgelaufen, alles erledigt)
  entfällt.
- **Elternkarte: „Alle freigeben" fragt einmal nach.** Der Knopf öffnet
  zuerst eine Rückfrage mit der Zahl der wartenden Antworten; erst der zweite
  Klick gibt alle frei. Die Wochenbalken tragen eine lesbare Zusammenfassung
  für Screenreader.
- **Panel: klarere Navigation und aufgeräumte Aufgabenseite.** Die Tabs sind
  mit ihrer Seite verbunden (`aria-controls`, `aria-labelledby`, `tabpanel`)
  und lassen sich mit den Pfeiltasten, Pos1 und Ende wechseln. KI-Generator,
  Tag-Verwaltung und Aufgaben-Austausch stehen als aufklappbare Bereiche unter
  der Aufgabentabelle, damit die Tabelle zuerst sichtbar ist. Der
  „Neu laden"-Knopf tritt optisch zurück, der Link zur Reset-Seite ist als
  Warnung erkennbar, die Tab-Leiste scrollt auf schmalen Bildschirmen
  horizontal, und auf Touch-Geräten sind auch kleine Tabellenknöpfe 44 px hoch.

## [Unreleased]

## [0.33.2] - 2026-12-20

### Behoben

- **Abgelaufene Aufgaben werden auch ohne Zuteilung als verpasst gespeichert.**
  Der Weck-Timer und der Dashboard-Abruf riefen `offer_due_tasks` auf, das bei
  leeren `assignments` aber sofort zurückkehrte -- vor `advance_expiry` und
  `sync_runs`. Eine offene Challenge ohne Zuteilung blieb dadurch im Zustand
  offen, und die automatische Verpasst-Markierung wurde nie persistiert. Jetzt
  werden Ablauf und Läufe zuerst verbucht; nur das Öffnen neuer Aufgaben bleibt
  ohne Zuteilung aus. Der Status-Sensor meldet weiterhin `expired`, und die
  Kinderkarte zeigt den abgelaufenen Zustand statt „Alles erledigt".

## [0.33.1] - 2026-12-19

### Behoben

- **Ein doppeltes Notify-Ziel blockiert den Eintrag nicht mehr.** Ein Ziel,
  das zwei Kind-Subentries trugen, ließ die Einrichtung mit einem
  `ValueError` abbrechen; der ganze Eintrag war nicht mehr ladbar. Jetzt lädt
  der Eintrag wieder, das Ziel bleibt beim ersten Kind in Subentry-Reihenfolge,
  weitere Kinder bekommen keine Notiz dorthin, und ein Reparaturhinweis
  (`child_notify_target_shared`) meldet den Konflikt. Das Kind-Formular lehnt
  ein bereits vergebenes Ziel mit dem Formfehler `notify_target_taken` ab,
  statt es erneut zu speichern.

## [0.33.0] - 2026-12-19

### Behoben

- **Aktive Zuteilungen liefern die Aufgabe automatisch.** Eine Zuteilung
  (Übung, Kind, Datumsfenster) legte zwar beim Bearbeiten den Lauf an, öffnete
  aber nie die erste Aufgabe: Die Kinderkarte blieb leer, bis ein Elternteil
  manuell eine Aufgabe anbot. Jetzt wird die fällige Aufgabe beim Laden, beim
  Speichern einer Zuteilung, nach jeder beantworteten/freigegebenen Aufgabe,
  beim Öffnen der Karte und über den Weck-Timer automatisch geöffnet
  (`auto_offer.py`, `logic/wakeups.py`). Der Weck-Timer plant zusätzlich
  Fensterbeginn/-ende, Wartezeit nach einem Fehlversuch und Periodengrenzen.
- **Keine freien Aufgaben ohne Zuteilung.** Ohne aktive Zuteilung bleibt die
  Kinderkarte wie bisher leer; ein Geschwisterkind ohne Zuteilung bekommt
  keine Aufgabe des anderen Kindes.

## [0.32.0] - 2026-12-18

### Behoben

- **Benachrichtigungen bleiben bei der richtigen Person.** Ein Elternteil konnte
  `persistent_notification` als eigenes Ziel eintragen -- und Core zeigt den
  generischen Hinweis in der Seitenleiste **jedem** Konto, auch der Nachbarin,
  die in LernTausch gar nicht registriert ist. Der Eltern-Pfad blockiert jetzt
  geteilte Dienste (`persistent_notification`, `send_message`) wie schon der
  Kind-Pfad (`logic/parents.py::parent_receives_notes`).
- **Ein Notify-Ziel gehört nur noch einem Kind.** Trug dasselbe Ziel mehrere
  Kinder, sah ein Gerät die Meldungen aller Kinder ohne offene Aufgabe. Der
  Eintrag lädt jetzt nicht mehr, wenn ein Ziel doppelt vergeben ist
  (`coordinator_config.py::configured_children` lehnt ein Duplikat ab).

### Behoben

- **Benachrichtigungen kommen nur noch bei den Richtigen an.** Vorher bekam der
  ganze Haushalt jede Meldung: Der generische Hinweis in der Seitenleiste wurde
  **immer** erzeugt, sobald es etwas zu melden gab -- und Core zeigt ihn in der
  Seitenleiste **jedes** Kontos, auch das der Kinder. Jetzt ist er der letzte
  Ausweg: Er entsteht nur noch, wenn **kein** Elternteil ein eigenes
  Notify-Ziel hat. Wer ein Ziel hinterlegt hat, wird auf seinem Gerät erreicht
  und sonst niemand.
- **Das Eltern-Formular speichert kein Notify-Ziel als Namen.** Die leere
  Auswahl („Kein Notify-Ziel“) wurde wörtlich gespeichert, stand so als Text in
  der Spalte *Benachrichtigung* und ließ den Elternteil intern als erreichbar
  gelten. Sie wird jetzt als *kein Ziel* gelesen -- auch in Einträgen, die den
  alten Wert noch gespeichert haben; eine Migration ist nicht nötig.
- **Die Elternverwaltung zeigt die Wirkung statt des Schalters.** Die Spalte
  *Benachrichtigung aktiv* steht auf *aus*, wenn ein Elternteil zwar den Schalter
  auf *an* hat, aber ohne Notify-Ziel keine Meldung erreichen kann. Die Spalte
  *Benachrichtigung* zeigt bei einem Elternteil ohne Ziel ein „—" statt eines
  Namens.

## [0.29.0] - 2026-12-18

### Hinzugefügt

- **Vorschau einer Aufgabe in der Aufgabentabelle.** Jede Zeile hat jetzt einen Button
  „Vorschau“. Er zeigt die Aufgabe so, wie das Kind sie auf der Kinderkarte sieht: Bild,
  Frage, Lösungshinweis, Antwortfeld und den Tipp-Button, wenn die Aufgabe einen Tipp hat.
  Der Titel steht nur für Eltern über der Karte. Gespeichert wird nichts.

## [0.28.0] - 2026-12-18

### Geändert

- **Übungs-Filter: Klasse, Schulart, Fach, Tags.** Beim Anlegen einer Übung lässt sich der Filter
  nun über Dropdowns wählen statt über freie Texteingaben: die Klasse (aus den vorhandenen
  Aufgaben), die Schulart (neu: Grundschule, Mittelschule, Realschule, Gymnasium), das Fach
  und die Tags (als auswählbare Themen, nicht mehr als kommaseparierter Text). Leer gelassene
  Felder schränken nicht ein. Im Backend wertet `exercise_candidates` die Schulart aus
  (`filter_school_type`).


### Geändert

- **Die Klassenstufe is configured and counts up on its own.** Im Kind-Formular
  gets a new Field „Klassenstufe" (1–12): ein Elternteil names the class the child
  is in **now**. LernTausch stores that class together with the school year it was
  set for -- its **anchor** -- and raises it by one every school year, so one
  setting follows the child through the whole time at school. Der Schuljahr starts
  on 1 **September** now (was 1 August), the German school rhythm.
- **Das Geburtsjahr stays the fallback.** Leaves the class field empty, and the
  class follows from the birth year again -- exactly as it did before v0.27.0, so
  an entry configured the older way reads unchanged. The add step refuses a form
  that names neither a class nor a birth year.
- **Manual adjustment stays.** The knob `number.grade` and the action
  `lerntausch_set_child_grade` correct the class of the running school year; the
  next time the child subentry is saved, today's class is written again together
  with the school year that runs today.
- **Config export carries the class.** JSON and CSV write the class and its anchor
  (`grade`, `grade_school_year`); a CSV with the header of an older version is
  still read (`CSV_LEGACY_COLUMNS`). The class of a child that names none stays
  out of the document, as it is derived.

## [0.30.0] - 2026-12-18

### Behoben

- **Zurücksetzen der Werte: Name-Bestätigung.** Das Zurücksetzen aller Werte eines Kindes
  lehnte die Bestätigung ab, wenn der Name des Kindes unsichtbare Formatzeichen enthielt
  (z. B. Zero-Width-Space durch Copy & Paste). `namesChild` streift solche Zeichen nun
  vor dem Vergleich, damit „Maurice" auch dann erkannt wird, wenn der gespeicherte Name
  unsichtbare Zeichen trägt.

## [0.26.0] - 2026-12-18

### Added

- **Title (`title`) and school type (`school_type`).** Two optional task fields in
  the JSON format, the JSON Schema, the CSV columns and the example. The title
  (at most 100 characters) names the task in the panel's lists and never reaches
  the child; the school type is `grundschule`, `mittelschule`, `realschule` or
  `gymnasium`.
- **Tags as comma-separated text.** A document may give `tags` as a list or as
  one text (`"Bruchrechnen, einheiten_umstellen"`); the CSV column is written with
  commas and still reads spaces.
- **Tag management.** The Tasks page lists the tags of your own tasks with their
  counts and renames, merges or deletes them (`lerntausch/manage_tags`, parent
  only). Exercise filters follow a rename or merge; a tag an exercise still
  filters by is not deleted.

## [0.25.0] - 2026-12-18

### Added

- **Solution hint (`solution_hint`).** An optional text per task that says how the
  result is to be entered, for example `12,4 g` or `34,34 km`, so answers are easy
  to verify. It is shown with the question on the child card and in the task list
  of the panel, and it is part of the JSON format, the JSON Schema, the CSV
  import/export and the example. A hint that contains the solution is refused.
- **Tip (`tip`).** An optional nudge per task. If a task has one, the child card
  shows "Give me a tip"; the tip is only fetched (`lerntausch/get_tip`, own
  challenge only) when the child presses it and never travels with the task.

## [0.24.0] - 2026-12-18

### Changed

- **Parent card: the per-child task button is gone.** Children get their tasks
  from the exercises assigned to them, so the card now has one
  "Übungen verwalten" / "Manage exercises" link to the exercises page of the
  panel. The state of the running exercise stays on each child's row.

## [0.23.0] - 2026-12-18

### Hinzugefügt

- **Zurücksetzen für Eltern.** Im Panel führt der kleine Link „Werte zurücksetzen …“
  neben dem Link zu den Einstellungen auf eine eigene Seite (kein Reiter, damit man
  sie nicht versehentlich trifft). Dort lässt sich **die Note eines Fachs**
  zurücksetzen (alle Übungsrunden des Kindes in diesem Fach) und **alles eines
  Kindes** (Runden, Aufgabenversuche, Punkte, Serien, Abzeichen, Privilegien,
  Sperren; Name, Klasse, Konto und Zuweisung bleiben). Beides fragt vorher; für das
  ganze Kind muss der Name des Kindes getippt werden.
- **Eine laufende Übung neu starten** („Neu starten“ auf der Übungsseite) fragt jetzt
  nach und entfernt auch die offenen Aufgaben der Runde.
- Neuer WebSocket-Befehl `lerntausch/reset_values` (nur Eltern).
## [0.22.4] - 2026-12-18

### Changed

- **The parent card's "Aufgabe stellen" / "Offer a challenge" button is now
  "Nächste Aufgabe starten" / "Start next task".** It starts the next task from
  the child's running exercise (it never handed out a single free-standing task).
  It is disabled while a task is already open or waits for approval. The button
  entity, the action and the child's notification use the same words.

## [0.22.5] - 2026-12-18

### Geändert

- **Kein Genehmiger-Feld mehr: Jedes Elternkonto darf freigeben.** Die
  Auswahl „Elternkonten“ in den Optionen entfällt; jedes über die
  Eltern-Subentries eingetragene Elternkonto bekommt automatisch die
  Elternrechte und darf bestätigen. Administratorkonten bleiben weiterhin
  Eltern. Alte Einträge mit gespeicherter `approvers`-Option laden sicher und
  verlieren den veralteten Schlüssel beim nächsten Speichern.
- **Panel und Übersetzungen bereinigt:** Der Abschnitt „Freigabeberechtigte
  Konten“ sowie das Feld „Elternkonten (auswählen)“ werden nicht mehr
  angezeigt; die Texte zum Eltern-Formular erklären stattdessen, dass jedes
  eingetragene Elternkonto freigeben darf.

## [0.22.3] - 2026-12-18

### Documentation

- **README rewritten in English** with a short description, a feature list and
  the Marketplace install steps.
- **Task format reference** `docs/task-format.md` (replaces
  `docs/aufgaben_austausch.md`): every field, type, required flag and limit of
  `lerntausch.tasks`, the validation rules, the CSV form, a JSON Schema
  (`docs/tasks.schema.json`) and a complete example
  (`docs/beispiele/tasks-complete.json`), tested with the code.
- **Screenshots re-made in dark mode** with the English UI; the screenshot
  script defaults to dark mode and English.

## [0.22.2] - 2026-12-18

### Behoben

- **Ein Kind lässt sich ohne Notify-Ziel anlegen.** Das Auswahlfeld für die
  Benachrichtigung startet jetzt mit „Kein Notify-Ziel“ vorausgewählt und ist
  keine Pflicht mehr — wer keine Benachrichtigung zuweisen will, kann das Kind
  direkt speichern. Ohne Ziel bekommt das Kind weiterhin keine Notiz.

### Neu

- **Schulart Grundschule.** Das Kind-Formular, die Schulart-Filter und die
  Anzeige in Karte und Panel kennen jetzt zusätzlich die **Grundschule**
  (Klassen 1 bis 4).

## [0.22.1] - 2026-12-18

### Behoben

- **Die Mindestnote einer Zuteilung ließ sich nicht ändern.** Die Auswahl
  „Bestanden ab Note“ im Zuteilungsformular übernahm eine geänderte Note
  nicht in den Formularzustand; beim Speichern wurde dadurch wieder die alte
  Note geschickt. Jetzt wird die geänderte Note gespeichert.
- **Standardnote einer neuen Zuteilung ist 3** statt 4 (im Panel und im
  Backend).

## [0.22.0] - 2026-12-17

### Geändert

- **Der Panel gets a clear look.** Die Seiten under *Settings > Devices &
  services* were hard to read: die Checkbox took the Width of a Field and
  laeret Bands across the Page. Now is a Tick a Box of 20px — outlined when
  off, filled in the Colour of your Theme when on — with its Label beside it;
  at a Screen that gets touched the Box becomes 26px big.
- **The Tables can be followed.** Eevery second Row is tinted, the Row under
  your Pointer is highlighted, and the Columns of the Ticks and of the Numbers
  are narrow and centered, so keeps the Text the Page. „On“ and „Off“ are
  little Pills now.
- **The Fields line up.** Every Field of the Toolbar has the same Height,
  above its Field the Label; a Number is as wide as needed only.
- **The Form you are filling in is a Card** with an accent Border; the
  Question before a Deleting is a Card with an error Border. The State of the
  Page is visible, not guessed.
- **The Panel shares the design tokens of the Cards** of the Dashboard now:
  same Radius, same touch targets, same Colours. A dark Theme stays dark.
- Nothing functions different: no Command, no Field and no Action changed.

## [0.21.0] - 2026-12-17

### Geändert

- **Neue Seite „Zuteilungen“.** Eine Übung sagt jetzt nur noch, welche
  Aufgaben dein Kind bekommt und wie viele; wer die Übung bekommt, wie lange,
  wofür und ab welcher Note sie bestanden ist, steht in einer eigenen
  Zuteilung (Kind, Übung, Zeitraum, Belohnung, Mindestnote). Ohne Zuteilung
  bekommt ein Kind keine Übung.
- **Noten von 1 bis 6 statt „X von Y richtig“.** Jede abgeschlossene Runde
  bekommt eine Note (90 % richtig oder mehr ist 1, 70 % 2, 50 % 3, 40 % 4,
  20 % 5, sonst 6). Bestanden ist, wenn die Note gleich oder besser ist als
  die Mindestnote der Zuteilung; nur beantwortete Aufgaben zählen in den
  Anteil, abgelaufene kommen später wieder.
- **Die Fach-Note auf der Kindkarte.** Die Karte zeigt die Noten je Fach
  (Durchschnitt der letzten abgeschlossenen Übungssätze) und leuchtet auf,
  wenn eine Note besser geworden ist. Wie viele Läufe einfließen, steht in
  den Optionen des Eintrags (Standard: 10; leer heißt: alle).
- **Aufgaben werden live gezogen.** Die nächste Aufgabe der Runde kommt erst
  dann aus dem Pool, wenn das Kind sie braucht — nie zweimal in derselben
  Runde.
- **Alte Übungen werden beim Update umgestellt.** Die alten Felder „davon
  richtig“, „Belohnung“, „für alle Kinder / einzelne“ und „Ab / Bis“ werden
  gelesen und in Zuteilungen umgewandelt; die Übung trägt sie nicht mehr.

## [0.20.0] - 2026-12-17

### Geändert

- **Kein Genehmiger mehr auf der Belohnungsseite.** Jedes Elternkonto darf eine
  wartende Antwort bestätigen und bestätigt dabei in seinem eigenen Namen.
  LernTausch trägt dafür das Home-Assistant-Konto des entscheidenden Elternteils
  in den ChoreOps-Aufruf ein und nennt ChoreOps als Beschriftung dessen
  Anzeigenamen; ohne entscheidendes Konto (etwa beim Ablauf einer Aufgabe) heißt
  es „LernTausch". Das Feld *Genehmiger* und die Zeilen je Elternkonto sind aus
  dem Panel und dem Formular unter *Konfigurieren* entfernt; gespeicherte alte
  Zuordnungen laden weiter, ihre Genehmiger-Angaben werden dabei verworfen.
- **Die Anfrage erreicht alle Eltern.** Eine richtig beantwortete Aufgabe, die
  auf Bestätigung wartet, benachrichtigt jetzt jedes Elternziel des Eintrags —
  nicht nur das erste oder ein fest eingetragenes Konto.
- **Die Freigabe-Erinnerung ist ehrlich.** Die Eltern-Benachrichtigung
  „Antwort wartet" erscheint nur noch, wenn wirklich eine Bestätigung wartet
  oder ein Reparatur-Hinweis zu sehen ist.

## [0.19.5] - 2026-12-17

### Behoben

- **„unknown tasks“ beim Speichern einer Übung, die echte Ursache.** Eine Übung,
  die von festen Aufgaben auf den Filter umgestellt wurde, behielt ihre alte
  Aufgabenliste unsichtbar: Das Formular leerte sie beim Umschalten nicht, das
  Backend speicherte sie mit, und die Bereinigung von v0.19.3 fasst nur Übungen
  mit festen Aufgaben an. Waren diese Aufgaben inzwischen gelöscht, lehnte jedes
  Speichern der Übung mit „unknown tasks [...]“ ab — obwohl die Seite gar keine
  festen Aufgaben zeigte. Jetzt hat eine Filter-Übung keine Aufgabenliste: Das
  Backend verwirft sie beim Speichern und beim Laden, die Seite schickt sie nur
  bei festen Aufgaben mit. Bestehende Übungen werden ohne Zutun bereinigt.

## [0.19.4] - 2026-12-17

### Behoben

- **Eine Übung mit festen Aufgaben lässt sich speichern, auch mit KI-Aufgaben.**
  Das Speichern prüfte die Aufgaben gegen nur eine Liste: v0.19.2 gegen die
  konfigurierten Aufgaben, v0.19.3 gegen die Aufgaben des Zustands. Beide
  Listen können eine Aufgabe, die die Seite gerade angeboten hat, für einen
  Moment nicht enthalten, und dann kam „unknown tasks [...]" zurück. Jetzt ist
  eine Aufgabe bekannt, wenn der Eintrag sie konfiguriert **oder** der Zustand
  sie hält (für Kinder genauso).
- **Der Zustand ist beim Neuladen nie halb fertig.** Der Coordinator setzte
  beim Aktualisieren für einen Moment den rohen gespeicherten Zustand ein und
  leitete die Aufgaben erst danach aus der Konfiguration ab. Ein Befehl, der
  genau dann kam (das Panel speichert eine Übung), sah die zuletzt angelegten
  Aufgaben nicht. Der abgeleitete Zustand wird jetzt in einem Schritt gesetzt.

## [0.19.3] - 2026-12-17

### Behoben

- **Eine Übung lässt sich wieder speichern.** Das Löschen einer Aufgabe
  vergaß sie auch in den Übungen: Eine Übung behielt die gelöschten Aufgaben
  und wurde beim Speichern mit „unknown tasks [...]" abgelehnt — obwohl die
  Seite genau diese Aufgaben angeboten hatte. Jetzt vergisst das Löschen sie
  auch dort (eine Übung ohne Aufgabe wechselt auf den Filter und behält Name,
  Quote und Belohnung), und die Runtime-Kopie einer Übung wird beim Ableiten
  wie die der Aufgabensätze bereinigt: Sie nennt nur noch Aufgaben, die der
  Eintrag kennt. Das Angebot startet wieder — ein Eintrag mit Übung gibt einem
  Kind nur die Aufgaben seiner Läufe, und eine Übung ohne Aufgabe hätte dem
  Kind gar keine gegeben.
- **Das Speichern prüft gegen die Aufgaben, die die Seite anbietet.** Eine
  Aufgabe, die der Eintrag nur noch im Zustand hält (eine, die ein Kind schon
  beantwortet hat), ist keine unbekannte Aufgabe — sie wird nicht mehr
  abgelehnt.
- **„Aufgabe stellen" sagt, was los ist.** Die Ablehnung des Angebots war ein
  `ValueError` aus der Logikschicht, und Home Assistant versteckt die Meldung
  eines unbekannten Fehlers: Auf der Karte stand nur `unknown_error`. Die
  Ablehnung trägt jetzt ihren Text; die Karten des Dashboards zeigen Fehler
  außerdem im Klartext statt als `[object Object]`.
- **Ein Schreibvorgang reißt den Inhalt nicht mehr entzwei.** Das Panel schreibt
  den Inhalt in mehreren Schritten, und Core lud den Eintrag sofort neu — der
  Eintrag konnte neu aufgesetzt werden, während der Schreibvorgang noch lief,
  und der neue Coordinator las einen halb geschriebenen Inhalt. Das Neuladen
  wartet jetzt einen Schritt im Ereignisloop.

## [0.19.2] - 2026-12-16

### Neu

- **Mehrere Genehmiger pro Kind.** Wer eine Antwort bestätigt, tritt bei
  ChoreOps in einem **Namen** auf. Hat die Familie mehrere Elternkonten, zeigt
  die Seite „Belohnungen" unter dem Genehmiger der Zuordnung jetzt **eine Zeile
  pro Elternkonto**: jeder Elternteil trägt den ChoreOps-Namen ein, in dem er
  selbst bestätigt. ChoreOps prüft dabei weiterhin dein Home Assistant-Konto —
  mit dem eigenen Namen des Kontos hört die Zuordnung auf, fremde Namen als
  Genehmiger durchzuschieben. Leer gelassen oder mit *entfernen* geleert: das
  Konto nutzt den Genehmiger oben. Gespeichert ist das schon länger
  (`parent_approvers` in der Zuordnung), zu sehen und zu ändern war es bisher
  nirgends; das Formular unter *Konfigurieren* bleibt bei dem einen Genehmiger
  der Zuordnung.

### Behoben

- **Die Seite „Übungen" lässt sich wieder speichern.** Beim Speichern stand dort
  „[object Object]". Das Speichern selbst ging, aber das Dokument, das die Seite
  danach liest, war schon wieder weg: Ein Schreibvorgang lädt den Eintrag neu
  (der Fortschritts-Sensor einer neuen Übung braucht eine neue Entität), und in
  der Lücke dazwischen war kein LernTausch-Eintrag mehr zu erreichen — das Lesen
  wurde mit „no LernTausch entry is set up on this Home Assistant" abgelehnt. Der
  Eintrag bleibt während des Neuladens erreichbar.
- **Fehlermeldungen sind lesbar.** Home Assistant antwortet auf einen abgelehnten
  WebSocket-Befehl mit einem Objekt (`code` und `message`), nicht mit einem
  Fehler. Die Seite zeigte deshalb immer „[object Object]" statt dessen, was
  wirklich passiert ist.
- **Die Zuordnung liest ihre Genehmiger wieder.** Die Genehmiger pro Elternkonto
  wurden als Liste von Paaren gespeichert, erwartet wird eine Zuordnung — eine
  einmal gespeicherte Zuordnung war nach dem Neustart nicht mehr brauchbar. Sie
  wird jetzt als Zuordnung gespeichert.

## [0.19.1] - 2026-12-16

### Behoben

- **„Jetzt verbinden" antwortet jetzt:** Der Knopf der Warnung hat nur gescrollt.
  Auf einem hohen Bildschirm passt die ganze Seite ins Fenster -- es gab nichts zu
  scrollen, und der Klick blieb ohne jede Rückmeldung. Das Formular „Kinder mit
  ChoreOps verbinden" bekommt nun den Fokus und für einen Moment einen Rahmen,
  der Sprung ist also immer zu sehen; ein zweiter Klick startet ihn neu.
- **Die Kartenauswahl zeigt nur die Karten des aktuellen Builds.** Das Modul
  definiert seine Elemente einmal und ersetzt seine Einträge in der Auswahl, statt
  sie zu häufen: ein Modul einer älteren Version (Asset-Snapshot ohne Neustart)
  kann nicht mehr danebenstehen. Die Karte von v0.17 bleibt als Alias registriert,
  nur ihre Auswahl verschwindet.
- **Der Genehmiger im Formular unter Konfigurieren:** Die Auswahl bot nichts an,
  weil ChoreOps für einen Genehmiger keine Entität anlegt. Jetzt stehen die
  Elternkonten dieses Home Assistant zur Wahl (derselbe Kreis, den auch der
  Eltern-Dialog bietet, ohne die Konten der Kinder); ein eigener Name lässt sich
  weiterhin eintippen, denn ChoreOps prüft die Rechte am Konto und der Name ist
  nur die Beschriftung seines Protokolls.

## [0.19.0] - 2026-12-16

### Geändert

- **Integrationsseite aufgeräumt:** Dort stehen nur noch Kinder und Elternkonten. Aufgaben,
  Aufgabensätze, Übungen und Belohnungen waren bisher Subentries und erschienen alle einzeln
  auf der Seite; sie liegen jetzt in den Eintragsdaten und werden auf der LernTausch-Seite
  verwaltet. Der Link „Aufgabe hinzufügen“ ist weg.
- **Migration:** Beim Start werden vorhandene Aufgaben, Sätze, Übungen und Belohnungen einmalig
  aus den Subentries in die Eintragsdaten übernommen. Nichts geht verloren, die Entitäten der
  Kinder bleiben unberührt.

## [0.18.7] - 2026-12-16

### Behoben

- **Genehmiger wählen:** Die Eltern stehen jetzt als Knöpfe direkt neben dem Feld (antippen
  genügt); die Vorschlagsliste eines Textfelds zeigt die Home-Assistant-App kaum an. Gibt es
  nur ein Elternkonto, ist es schon eingetragen.
- Die LernTausch-Seite zeigt ihre Version neben der Überschrift. So sieht man sofort, ob der
  Browser noch eine alte Fassung zeigt.

## [0.18.6] - 2026-12-16

### Behoben

- **„Noch nicht mit ChoreOps verbunden“:** Die Warnung erscheint nur noch für Kinder, die in
  einer aktiven Übung eine Belohnung bekommen können, die in ChoreOps gebucht wird, und nur
  wenn ChoreOps eingerichtet ist. Sie sagt jetzt, was fehlt (ChoreOps-Konto und Genehmiger),
  und hat einen Knopf „Jetzt verbinden“, der zum Formular springt.
- **Genehmiger wählen:** ChoreOps gibt seine Eltern nicht als Liste heraus, deshalb blieb die
  Auswahl leer. Der Genehmiger ist jetzt ein Textfeld mit Vorschlägen (Elternkonten von Home
  Assistant); ChoreOps nimmt den Namen so an, wie er eingetragen wird.
- **ChoreOps-Konto des Kindes:** Die Auswahl zeigte Gerätenamen wie „Anna (ChoreOps)“ und
  „System (ChoreOps)“. Jetzt stehen dort nur die echten Namen der Kinder („Anna“), so wie
  ChoreOps sie beim Buchen erwartet, und das Konto mit dem Namen des Kindes ist schon
  vorausgewählt. Geprüft mit ChoreOps 1.6.0 in Home Assistant 2026.12.2.
- **Hinweise im Panel:** verständliche Sätze auf Deutsch und Englisch statt technischer
  Schlüssel wie `kidschores_detected`. Der Hinweis `choreops_reward_privilege_unknown`
  erschien fälschlich für jede Belohnung seit v0.17.0 und ist weg.

### Geändert

- **Integrationsseite aufgeräumt:** „Regel hinzufügen“, „Prämie hinzufügen“,
  „ChoreOps-Zuordnung hinzufügen“ und „ChoreOps-Prämie hinzufügen“ sind weg; das geht alles
  auf der LernTausch-Seite. Das Zahnrad führt zur LernTausch-Seite. Kind, Elternkonto und
  eigene Aufgabe lassen sich dort weiter anlegen, bis die LernTausch-Seite das auch kann.

## [0.18.5] - 2026-12-16

### Behoben

- **„LernTausch Bubble Card“:** Unter „Karte hinzufügen → Nach Entität“ standen für einen
  LernTausch-Sensor nur fremde Vorschläge, z. B. die Schaltfläche von Bubble Card (falls aus
  dem Marketplace installiert). Die kennt LernTausch nicht und lässt sich dafür nicht
  einstellen. Jetzt schlagen sich die eigenen Karten dort selbst vor:
  „LernTausch – Kind - <Name>“ (schon auf das Kind eingestellt) und „LernTausch – Eltern“.
- Elternanleitung: beide Wege („Nach Karte“ und „Nach Entität“) beschrieben, mit Hinweis,
  dass Bubble Card keine LernTausch-Karte ist.

## [0.18.4] - 2026-12-16

### Behoben

- **Kinderkarte einrichten:** Der Editor listet die Kinder mit Namen statt Home Assistants
  Entitätsauswahl („Status“ für jeden Sensor). Voreinstellung ist „Automatisch“: ein Kind
  mit eigenem Konto sieht immer seine eigene Karte, mit nur einem Kind auch das
  Elternkonto. `getStubConfig` war nie an der Karte, die Voreinstellung wirkte nicht.
- Ohne gewähltes Kind oder mit einer Entität, die es nicht gibt, zeigte die Karte
  „Alles erledigt – stark!“. Jetzt sagt sie, was fehlt.
- Anleitung, README und Beispiel-Dashboards nannten `sensor.anna_status`. Die Entitäten
  heißen nach Eintrag und Kind, z. B. `sensor.lerntausch_anna_status`. Korrigiert, mit
  Schritt-für-Schritt „Karte hinzufügen → Nach Karte → LernTausch“ und einem Test für die
  Beispiele.

## [0.18.3] - 2026-12-16

### Neu

- **Benachrichtigungen zu Übungen.** Das Kind bekommt an sein Benachrichtigungsziel
  „Übung hat begonnen“, „geschafft!“ (mit Belohnung), „nicht geschafft“ (mit dem
  nächsten Anlauf) und „abgelaufen“, jeweils mit Kind, Übung und Zählern. Die Eltern
  bekommen das Ergebnis als allgemeine Notiz ohne Namen. Neue Schalter
  „Benachrichtigung: Übung (Kind/Elternteil)“ in den Einstellungen (Standard: an),
  Ruhezeiten gelten. Deutsch und Englisch nach der Sprache von Home Assistant.

Details: [`docs/RELEASE-v0.18.3.md`](docs/RELEASE-v0.18.3.md).

## [0.18.2] - 2026-12-15

### Behoben

- **Benachrichtigungen kommen in der Sprache von Home Assistant.** Die Hinweise an
  Kinder („Aufgabe noch offen“, „keine Aufgabe offen“), an die Eltern (Ergebnis,
  Bestätigung, Ablauf, Sperre) und der Hinweis in der Seitenleiste kamen immer auf
  Englisch. Die Texte stehen jetzt in den Übersetzungsdateien und folgen
  `Einstellungen > System > Allgemein > Sprache` (Deutsch und Englisch; `de-CH` &
  Co. nutzen Deutsch, andere Sprachen Englisch). Die Fälligkeit steht als Uhrzeit
  (`16:30`) statt als Zeitstempel im Text.
- Die ChoreOps-Anbindung meldet Freigaben, Ablehnungen, Abläufe und Boni jetzt auch ohne
  eingetragenen Approver. ChoreOps legt keine Approver-Entitäten an, sodass die Auswahl im
  Zuordnungsformular leer blieb und jeder Aufruf als `choreops_link_broken` abgebrochen
  wurde. Als Name für ChoreOps' Protokoll dient nun der des entscheidenden Elternteils
  (beim Ablauf `LernTausch`); ein eigener Name lässt sich im Formular eintippen.
- Die ChoreOps-Prämie genehmigt die Belohnung direkt (`approve_reward`) statt vorher
  noch `redeem_reward` aufzurufen. ChoreOps prüft beim Einlösen den vollen Preis, bevor ein
  `cost_override` bekannt ist — eine geschenkte Belohnung (`0`) scheiterte deshalb bei einem
  Kind ohne Punkte. Die direkte Genehmigung prüft den eingetragenen Preis und bucht die
  Belohnung in einem Schritt.

Details: [`docs/RELEASE-v0.18.2.md`](docs/RELEASE-v0.18.2.md).

## [0.18.1] - 2026-12-15

### Neu

- **Sensor je Kind und Übung** (`sensor.<kind>_<übung>_fortschritt`): Zustand
  `not_started`/`open`/`passed`/`failed`/`expired`, Zähler als Attribute.
- **Ereignisse** `lerntausch_exercise_started`, `lerntausch_exercise_passed`,
  `lerntausch_exercise_failed`, `lerntausch_exercise_expired` für Automationen.

Details: [`docs/RELEASE-v0.18.1.md`](docs/RELEASE-v0.18.1.md).

## [0.18.0] - 2026-12-15

### Neu

- **Zwei Karten statt einer.** `LernTausch – Kind` zeigt Level, Punkte, Serie,
  Abzeichen und die offene Aufgabe. `LernTausch – Eltern` zeigt die offenen
  Freigaben (mit dem Hinweis, was die Freigabe auslöst) und den Stand aller
  Kinder. Der alte Kartentyp `custom:lerntausch-cards` bleibt als Alias
  erhalten – bestehende Dashboards laufen weiter.
- **Gamifikation:** Punkte für richtige Antworten, Level mit Fortschrittsbalken,
  eine Tages-Serie (🔥 Tage in Folge) und Abzeichen (erste Aufgabe, 10 Aufgaben,
  5 Tage in Folge, Level 5, perfekte Übung …).
- **Punkte erst nach der Freigabe:** eine Antwort, die auf die Bestätigung
  wartet, zählt erst, wenn ein Elternteil sie freigibt.
- **Die Karte kennt alle neun Zustände des Ablaufs** – auch „wartet auf
  Freigabe" und „abgelehnt", die die alte Karte nicht anzeigen konnte.
- **Neuer WebSocket-Befehl** `lerntausch/get_dashboard`: die Karten lesen ein
  schlankes Dokument statt des kompletten Zustands.
- **Neue Optionen:** Punkte je richtiger Antwort, Bonus für den ersten Versuch,
  Serienbonus, Tagesziel und der Schalter für die Abzeichen.
- **Das Panel** bekommt den Look der Karten und zeigt Level, Punkte und Serie
  in der Kinder-Tabelle.

### Behoben

- Das **Formular zum Anlegen eines Kindes** war auf einer frischen
  Installation nicht abschickbar: ohne einen Notify-Dienst hatte die Auswahl
  keine Einträge, und Home Assistant weist auch den leeren Wert ab. Die
  Auswahl bietet jetzt immer „kein Notify-Ziel" an.
- **Punkte, Serie und Abzeichen** gingen bei jedem Neustart von Home Assistant
  verloren: sie gehören jetzt zu den Laufzeitdaten des Kindes.
- Die **Schulart** steht in der Karte als Name („Mittelschule") und nicht
  mehr als Schlüssel („mittelschule").
- Die **Wochenbalken** der Elternkarte sind an Tagen ohne Aufgabe grau und
  nicht mehr grün.

### Geändert

- **Modernes Layout:** die Karten folgen dem Home-Assistant-Theme, haben große
  Touch-Ziele, Fortschrittsbalken, Animationen und eine Erfolgs-Anzeige mit
  Punkten.
- Die Karten und das **Config-Panel** sind **Lit-Elemente**: der Fokus bleibt
  beim Tippen erhalten, und die Frontend-Tests laufen gegen ein echtes DOM.
- Die Karten wurden in einem **echten Home Assistant** geprüft (die Bilder im
  README stammen daraus).

Details: [`docs/RELEASE-v0.18.0.md`](docs/RELEASE-v0.18.0.md).

## [0.17.1] - 2026-12-15

### Neu

- Übungen **täglich, wöchentlich oder monatlich**: einmal pro Zeitraum bestehen;
  Wochentag bzw. Tag im Monat und Uhrzeit wählbar (Standard Montag 00:00).
- Eine Runde, die am Ende des Zeitraums nicht fertig ist, **verfällt**: sie zählt nicht
  als „nicht bestanden“, und eine neue startet.
- **Ab / Bis**: Start- und Enddatum je Übung.
- **Verlauf** je Übung im Panel (bestanden, nicht bestanden, verfallen).

Details: [`docs/RELEASE-v0.17.1.md`](docs/RELEASE-v0.17.1.md).

## [0.17.0] - 2026-12-15

### Neu

- Panel-Reiter **„Übungen“**: welche Aufgaben (Filter nach Fach, Klasse, Themen,
  Sätzen, Sprache oder feste Aufgaben), wie viele (X), wie viele richtig (Y), für
  welche Kinder, welche Belohnung, einmal oder immer wieder, optionale Wartezeit
  nach „nicht bestanden“. Nur der erste Versuch zählt. Je Kind der Stand („6 von 10
  erledigt, 5 richtig, braucht noch 2“), „Neu starten“, Hinweis bei zu wenig Aufgaben.
- Sobald es eine Übung gibt, bekommt ein Kind nur noch Aufgaben aus seinen Übungen,
  eine nach der anderen. Abgelaufene Aufgaben zählen nicht als falsch.

### Geändert

- **Belohnungen ohne Aufgaben**: eine Belohnung ist nur noch Name und optional
  ChoreOps-Belohnung; sie wird für eine bestandene Übung gegeben.

### Migration

- Einmalig beim Start: jede alte Belohnung (Regel) wird zu einer Belohnung und einer
  Übung mit genau ihren Aufgaben (alle richtig, „Immer wieder“).

Details: [`docs/RELEASE-v0.17.0.md`](docs/RELEASE-v0.17.0.md).

## [0.16.0] - 2026-12-15

### Geändert

- **Nur Aufgabensätze weisen Aufgaben zu**: Ein Kind bekommt genau die Aufgaben der
  aktiven Sätze, die bei ihm angehakt sind. Aufgaben ohne Satz bekommt niemand.
- Neue Tabelle **Sätze × Kinder** mit „Alle (auch neue Kinder)“, „Aktiv“ und dem neuen
  Schalter **„An Klasse anpassen“** je Satz; je Kind „Aufgaben / davon passend“.
- **Ausnahmen statt Kinderfilter**: Aufgaben ankreuzen, „Für Kind ausblenden“; beim
  Kind „Wieder einblenden“. Die Filterfelder sind aus dem Kinder-Formular entfernt.
- Schalter je Kind **„Wenn nichts passt: Rechenaufgaben erzeugen“**.
- Neue Aufgaben (Import, KI, Einstellungen, Katalog) landen immer in einem Satz
  (Deck-Name oder „Allgemein“); der gewählte Ziel-Satz bleibt gespeichert.

### Migration

- Einmalig beim Start: Aufgaben ohne Satz kommen in „Allgemein“ (für alle Kinder),
  alte Sätze ohne Kinder gelten für alle, die Filter der Kinder werden zu Ausnahmen.
  Jedes Kind bekommt danach dieselben Aufgaben wie vorher.

Details: [`docs/RELEASE-v0.16.0.md`](docs/RELEASE-v0.16.0.md).

## [0.15.0] - 2026-12-15

### Neu

- Panel-Reiter **„Belohnungen“** ersetzt „Regeln“, „Prämien“ und „ChoreOps“: eine
  Belohnung wird in einem Formular angelegt (Name, Aufgaben oder ein ganzer Satz,
  Bestätigung, ChoreOps-Belohnung aus der echten ChoreOps-Liste, Punkte), mit kurzer
  Erklärung, wie alles zusammenhängt.
- **Kinder mit ChoreOps verbinden** direkt im Panel: ChoreOps-Konto und Genehmiger je
  Kind, mit Hinweis, welches Konto ChoreOps prüft.

### Geändert

- Eine Belohnung (ChoreOps-Belohnung, Geräte-Aktion, Ereignis `lerntausch_reward_granted`)
  wird bei **jeder** richtig gelösten Aufgabe ausgelöst, nicht nur beim ersten Mal.
- ChoreOps-Belohnungen werden direkt mit `approve_reward` gebucht, ohne vorheriges
  `redeem_reward`. Damit klappen geschenkte Belohnungen (Punkte 0) auch, wenn das Kind
  zu wenig Punkte hat.

Details: [`docs/RELEASE-v0.15.0.md`](docs/RELEASE-v0.15.0.md).

## [0.14.1] - 2026-12-15

### Behoben

- Automatisch erzeugte Rechenaufgaben (z. B. `math:g3:7-3`) standen im Panel „Aufgaben“
  ohne Fach und ließen sich nicht löschen. Sie haben jetzt das Fach Mathematik und lassen
  sich einzeln und per Mehrfachauswahl löschen; offene Herausforderungen und Ergebnisse
  dazu gehen mit. Bestehende Installationen brauchen nichts weiter, das Fach wird beim
  Anzeigen bestimmt.

Details: [`docs/RELEASE-v0.14.1.md`](docs/RELEASE-v0.14.1.md).

## [0.14.0] - 2026-12-15

### Neu

- **Aufgaben löschen** im Panel, einzeln oder mehrfach, immer mit Rückfrage; Verweise in
  Regeln, Aufgabensätzen und Kinderfiltern werden mit entfernt (nur Eltern).
- **Aufgabensätze**: anlegen, benennen, aktivieren/pausieren, Kindern zuweisen, Aufgaben
  zuordnen, einzeln exportieren und löschen. Eine Aufgabe in Sätzen bekommt nur ein Kind,
  dem einer ihrer aktiven Sätze zugewiesen ist; Aufgaben ohne Satz bekommen alle wie bisher.
- Panel zeigt „Wer bekommt was“ je Kind, filtert nach Kind und Satz; Import (Deck-Name)
  und KI-Generator füllen einen Satz; das JSON-Backup enthält die Sätze.

Details: [`docs/RELEASE-v0.14.0.md`](docs/RELEASE-v0.14.0.md).

## [0.13.1] - 2026-12-15

### Neu

- Beispiel-Dashboards in `docs/beispiele/` (Eltern, Kind-Tablet, Mushroom), ein Abschnitt
  zum Fortschritt in der Kachel (`custom:lerntausch-progress`) in der Elternanleitung und
  eine Checkliste für den Marketplace-Katalog in `docs/marketplace.md` (AP23).

### Geändert

- Arbeitsplan: Q6-Q13 als entschieden markiert; Changelog-Link zu v0.11.0 ergänzt.

Details: [`docs/RELEASE-v0.13.1.md`](docs/RELEASE-v0.13.1.md).

## [0.13.0] - 2026-12-15

### Neu

- **Statistik in der Elternkarte** (Schalter `show_statistics`, Vorgabe aus): je Kind
  richtig/gelöst heute, in 7 Tagen und im Verlaufsfenster, Anteil richtig, Ø Versuche
  einer richtigen Antwort und offene Aufgaben. Eine Kinderkarte zeigt sie nie (AP20).

Details: [`docs/RELEASE-v0.13.0.md`](docs/RELEASE-v0.13.0.md).

## [0.12.0] - 2026-12-14

### Neu

- Aufgaben können ein Bild haben: Upload im Panel je Aufgabe, Anzeige über der Frage in der
  Kinder-Karte, Feld `image` im Austauschformat (eingebettete Bilder werden beim Import
  gespeichert) (AP82).
- Aufgaben mit KI generieren: im Panel-Reiter „Aufgaben“ über eine AI-Task-Entität von
  Home Assistant (z. B. Ollama), mit Fach, Klasse, Anzahl, Sprache und Wunsch; jede
  Aufgabe wird wie beim Import geprüft, Vorschau mit Übernehmen oder Neu generieren (AP83).
- Sprache pro Aufgabe (`lang`) mit Filter im Panel, Fach pro Aufgabe (`subject`) (AP83, AP84).

### Behoben

- Rund 60 deutsche Texte in Optionen, Elternteil-Formular und Katalog-Aktion waren halb
  englisch oder fehlerhaft (AP84).
- Das Aufgabenformular verliert beim Speichern Tags, Fach, Sprache und Bild nicht mehr (AP82).

Details: [`docs/RELEASE-v0.12.0.md`](docs/RELEASE-v0.12.0.md).

## [0.11.0] - 2026-12-14

### Neu

- **Die Karte als Feature** (`custom:lerntausch-progress`): der Fortschritt eines Kindes
  -- die Phase in Worten, die Versuche und das Ablauf-Fenster -- lässt sich an die
  Tile-Karte von Home Assistant hängen und an eine Mushroom-Karte, deren `features:`
  sie ebenfalls nimmt. Die Anzeige liest nur `hass.states` (kein Rundlauf, keine
  WebSocket-Frage) und zeigt für jede andere Entität nichts an.

Details: [`docs/RELEASE-v0.11.0.md`](docs/RELEASE-v0.11.0.md).

## [0.10.1] - 2026-12-14

### Geändert

- CI: Frontend baut mit Node 22, die Entwicklungswerkzeuge stehen als `dev`-Gruppe in
  `pyproject.toml` (CI, README und CONTRIBUTING nutzen sie gemeinsam) (AP69).
- Releases laufen erst nach grünen Tests; `hacs/action` und `hassfest` sind auf feste
  Commits gepinnt; ein zusätzlicher Job testet gegen Home Assistant 2026.12.2 (AP70).
- Docstrings ohne Arbeitspaket-Verweise in Klammern; `CHANGELOG.md` neu,
  `docs/STATUS.md` auf den aktuellen Stand gekürzt (alte Notizen in `docs/archive/`) (AP73, AP74).
- Elternanleitung: klare Empfehlung für eigene Home-Assistant-Konten pro Kind (AP74).

## [0.10.0] - 2026-12-14

- Aufgaben im Panel importieren und exportieren, Zahlen wie „1.000“ und „12kg“, weniger Schreibzugriffe.
  Details: [`docs/RELEASE-v0.10.0.md`](docs/RELEASE-v0.10.0.md).

## [0.9.0] - 2026-12-14

- Fristen mit Zeitzone, Ablauf und Sperr-Ende kommen von selbst an, Tests gegen ein echtes Home Assistant.
  Details: [`docs/RELEASE-v0.9.0.md`](docs/RELEASE-v0.9.0.md).

## [0.8.3] - 2026-12-14

- Sicherheits- und Datenfix: ein Eintrag, ein Speicher; Entitäten prüfen die Elternrechte.
  Details: [`docs/RELEASE-v0.8.3.md`](docs/RELEASE-v0.8.3.md).

## [0.8.2] - 2026-12-14

- Hotfix: Die ChoreOps-Hälfte kann den Konfigurationsfluss nicht mehr killen.
  Details: [`docs/RELEASE-v0.8.2.md`](docs/RELEASE-v0.8.2.md).

## [0.8.1] - 2026-12-14

- ChoreOps-Anbindung repariert (500 im Konfigurationsfluss) und optional schaltbar.

## [0.8.0] - 2026-12-14

- Die Einstellungsseite hat jetzt Bereiche und eine eigene Aufgabenverwaltung.
  Details: [`docs/RELEASE-v0.8.0.md`](docs/RELEASE-v0.8.0.md).

## [0.7.2] - 2026-12-11

- Hotfix: Mit einer ChoreOps-Zuordnung lädt LernTausch wieder.
  Details: [`docs/RELEASE-v0.7.2.md`](docs/RELEASE-v0.7.2.md).

## [0.7.1] - 2026-12-11

- Aufgaben austauschen wie bei Anki, und das Config-Panel lädt wieder.
  Details: [`docs/RELEASE-v0.7.1.md`](docs/RELEASE-v0.7.1.md).

## [0.7.0] - 2026-12-11

- ChoreOps-Prämien und überarbeitetes Config-Panel.
  Details: [`docs/RELEASE-v0.7.0.md`](docs/RELEASE-v0.7.0.md).

## [0.6.1] - 2026-12-11

- Hotfix: der Einrichtungsdialog lädt wieder.
  Details: [`docs/RELEASE-v0.6.1.md`](docs/RELEASE-v0.6.1.md).

## [0.6.0] - 2026-12-10

- Die Eltern bekommen ihre eigene Oberfläche: wartende Antworten bestätigen oder ablehnen, Config-Panel, Export/Import.
  Details: [`docs/RELEASE-v0.6.0.md`](docs/RELEASE-v0.6.0.md).

## [0.5.0] - 2026-12-09

- Dritte Ausbaustufe nach der Bestandsaufnahme: die Produktlücken.

## [0.4.0] - 2026-12-08

- Zweite Ausbaustufe nach der Bestandsaufnahme.

## [0.3.2] - 2026-12-08

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.3.1] - 2026-12-08

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.3.0] - 2026-12-08

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.9] - 2026-12-08

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.8] - 2026-12-07

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.7] - 2026-12-07

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.6] - 2026-12-07

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.5] - 2026-12-07

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.4] - 2026-12-07

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.3] - 2026-12-07

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.2] - 2026-12-06

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.1] - 2026-12-06

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.2.0] - 2026-12-05

- Frühe Ausbaustufe; Details im Commit-Verlauf.

## [0.1.0] - 2026-12-05

- Frühe Ausbaustufe; Details im Commit-Verlauf.

[0.10.1]: https://github.com/icem0/lerntausch/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/icem0/lerntausch/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/icem0/lerntausch/compare/v0.8.3...v0.9.0
[0.8.3]: https://github.com/icem0/lerntausch/compare/v0.8.2...v0.8.3
[0.8.2]: https://github.com/icem0/lerntausch/compare/v0.8.1...v0.8.2
[0.8.1]: https://github.com/icem0/lerntausch/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/icem0/lerntausch/compare/v0.7.2...v0.8.0
[0.7.2]: https://github.com/icem0/lerntausch/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/icem0/lerntausch/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/icem0/lerntausch/compare/v0.6.1...v0.7.0
[0.6.1]: https://github.com/icem0/lerntausch/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/icem0/lerntausch/compare/v0.5.0...v0.6.0
[0.5.0]: https://github.com/icem0/lerntausch/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/icem0/lerntausch/compare/v0.3.2...v0.4.0
[0.3.2]: https://github.com/icem0/lerntausch/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/icem0/lerntausch/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/icem0/lerntausch/compare/v0.2.9...v0.3.0
[0.2.9]: https://github.com/icem0/lerntausch/compare/v0.2.8...v0.2.9
[0.2.8]: https://github.com/icem0/lerntausch/compare/v0.2.7...v0.2.8
[0.2.7]: https://github.com/icem0/lerntausch/compare/v0.2.6...v0.2.7
[0.2.6]: https://github.com/icem0/lerntausch/compare/v0.2.5...v0.2.6
[0.2.5]: https://github.com/icem0/lerntausch/compare/v0.2.4...v0.2.5
[0.2.4]: https://github.com/icem0/lerntausch/compare/v0.2.3...v0.2.4
[0.2.3]: https://github.com/icem0/lerntausch/compare/v0.2.2...v0.2.3
[0.2.2]: https://github.com/icem0/lerntausch/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/icem0/lerntausch/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/icem0/lerntausch/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/icem0/lerntausch/releases/tag/v0.1.0

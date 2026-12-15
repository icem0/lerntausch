# Release v0.18.0 — Das Dashboard wird neu gebaut

![Die Kinderkarte](bilder/karte-kind.png)

![Die Elternkarte](bilder/karte-eltern.png)

Dieses Release baut das **Dashboard** von Grund auf neu. Die Karten sind über
zehn Arbeitspakete organisch gewachsen und folgten dabei keinem Plan mehr; der
Plan steht jetzt in `docs/WORKINGPLAN.md` §16, und dieses Release setzt ihn um.

## Was sich für die Familie ändert

### Zwei Karten statt einer

Bisher war **eine** Karte für alles zuständig: für das Kind, für die offenen
Freigaben der Eltern und für die Statistik. Zwei Schalter (`show_approvals`,
`show_statistics`) entschieden, was sie zeigte — und die Elternansicht
verlangte trotzdem die Auswahl eines Kindes, obwohl sie alle Kinder zeigte.

Jetzt gibt es **zwei Karten**:

| Karte | Für | Was sie zeigt |
|-------|-----|---------------|
| `custom:lerntausch-child-card` | das Kind | Level, Punkte, Serie, Abzeichen, die offene Aufgabe, der Stand der Übung und was der Ablauf gerade erwartet |
| `custom:lerntausch-parent-card` | die Eltern | die offenen Freigaben (mit dem Hinweis, was die Freigabe auslöst) und alle Kinder mit Level, Punkten, Serie und der Woche |

Die Elternkarte braucht **keine Auswahl** — sie spricht für alle Kinder des
Eintrags. Und sie sagt in einem Satz Bescheid, wenn das Konto kein
Elternkonto ist, statt eine leere Seite zu zeigen.

Der alte Typ `custom:lerntausch-cards` bleibt als **Alias** der Kinderkarte
registriert: ein von Hand geschriebenes Dashboard läuft weiter. Er steht
nicht mehr im Karten-Picker.

### Die Karte sagt endlich, worauf sie wartet

Der Ablauf kennt **neun Zustände** — die alte Karte konnte aber nur sechs
anzeigen. Fehlend waren vor allem zwei:

* **„Deine Antwort wartet auf die Freigabe"** — der wichtigste Zustand für
  ein Kind, das gerade richtig gerechnet hat und nun nichts tun kann;
* **„Die Antwort wurde abgelehnt"** — mit dem Hinweis, die Eltern zu fragen.

Dazu kommen jetzt ein **Countdown** bis zum Ende der Sperre und bis zum
Ablauf der Aufgabe, ein **Fortschrittsbalken** zum nächsten Level und der
**Stand der Übung** („6 von 10 geschafft") mit dem, was sie bringt.

### Gamifikation

* **Punkte** für jede richtige Antwort (Standard: 10, im ersten Versuch 15).
* **Level** aus den Punkten (0, 50, 120, 220, 350, …) mit einem
  Fortschrittsbalken.
* **Serie** (🔥): die Tage in Folge, an denen das Kind gearbeitet hat.
* **Abzeichen**: erste Aufgabe, zehn Aufgaben, fünfzig Aufgaben, zehn richtige
  Antworten, drei Tage in Folge, sieben Tage in Folge, Level 5 und eine
  perfekte Übung.

Alles ist **positiv** und **frei von Strafe**: die Serie zählt, sie nimmt
nichts weg, und die Klasse senkt sich weiterhin nach zwei Fehlern — aber das
ist der Ablauf und nicht das Spiel.

**Wichtig:** Die Punkte kommen **erst nach der Freigabe**. Eine richtige
Antwort, die auf die Bestätigung eines Elternteils wartet, zählt erst, wenn
sie freigegeben ist. Eine abgelehnte Antwort zählt gar nicht.

Die Werte lassen sich in den **Einstellungen** des Eintrags ändern: Punkte je
richtiger Antwort, Bonus für den ersten Versuch, Serienbonus (mit einer
Obergrenze), Tagesziel und ein Schalter für die Abzeichen.

### Modernes Layout

Die Karten folgen dem **Home-Assistant-Theme** (hell, dunkel, farbig) und
haben: große Touch-Ziele (48 px), abgerundete Karten, einen Fortschrittsbalken,
große Multiple-Choice-Kacheln mit Buchstaben, eine Erfolgsanzeige mit den
gesammelten Punkten und eine leere Karte, die den **leeren Zustand** erklärt
statt ihn zu verstecken.

Die Karten sind **Lit-Elemente**: die Antwort bekommt beim Tippen nicht den
Fokusverlust, den die alte Karte hatte, und die Frontend-Tests laufen gegen
ein **echtes DOM** (`happy-dom`) statt gegen eine Attrappe.

## Was sich für die Technik ändert

### Ein Befehl für die Karten

`lerntausch/get_dashboard` liefert je nach Rolle das passende Dokument:
das Kind bekommt seine eigene Karte, die Eltern bekommen alle Kinder und die
wartenden Antworten. Vorher zog die Elternkarte den **kompletten Zustand**
über die Leitung — jede Aufgabe mit ihrem Payload und jede Ergebniszeile des
Verlaufsfensters.

Das Dokument ist eine **Whitelist**: die Schlüssel, die die richtige Antwort
nennen (`correct`, `target`, `answers`, `word`), kommen nicht mit. Und die
Punkte stehen **nicht** im Entity-Attribut, denn ein Attribut sieht jeder
Benutzer — auch das Geschwister.

### Die Punkte liegen am Kind

Neue Felder am Kind: `points`, `total_solved`, `total_correct`, `day_streak`,
`last_active_day` und `badges`. Sie sind **optional**, damit ein Dokument von
vor diesem Release unverändert lädt. Und es wird **nichts nachgerechnet**: ein
Kind, das schon da war, startet bei 0 Punkten — eine stille Falschangabe wäre
schlimmer als ein leerer Zähler.

### Neue Ereignisse

`lerntausch_points_earned` und `lerntausch_level_up` melden die Gamifikation
auf dem Home-Assistant-Bus, damit eine Automation darauf reagieren kann. Der
Zahlungsgrund eines Kindes ist nie in der Nutzlast.

## Migration

* **Nichts zu tun.** Die Integration läuft weiter, die Kind- und die
  Elternansicht bleiben, und die alte Karte funktioniert.
* **Empfohlen:** Ersetze im Dashboard die alte Karte durch die beiden neuen
  (`LernTausch – Kind` und `LernTausch – Eltern`). Die alte Karte sagt
  einen Hinweis, wenn sie die Schalter `show_approvals` oder
  `show_statistics` noch trägt.
* **Die Punkte starten bei null.** Wer die Punkte der Vergangenheit zählen
  will, muss sie nicht zählen: es gab keine.

## Bekannte Grenzen

* Das **Panel** (Einstellungen → Geräte & Dienste → LernTausch) trägt den
  neuen Look und den Punktestand der Kinder, ist aber im Inneren noch der
  alte Renderer. Der Port auf Lit ist der Rest von AP93.
* Die **Punkte stehen nicht im Card-Feature** (`custom:lerntausch-progress`):
  das Feature liest nur die Entitäten, und die Punkte stehen in der
  rechtsgefilterten Ansicht. Eine Mushroom-Karte zeigt daher die Phase, nicht
  das Level.

## Die Arbeitspakete

Der ganze Plan steht in `docs/WORKINGPLAN.md` §16: AP85 (Plan), AP86 (das
Bewertungsmodell), AP87 (die Punkte werden vergeben), AP88 (die
Dashboard-Ansichten), AP89 (das Lit-Fundament), AP90 (die Kindkarte), AP91
(die Elternkarte), AP92 (der Alias und die Migration), AP93 (das Panel), AP94
(die Einstellungen), AP95 (die Tests) und AP96 (diese Doku).

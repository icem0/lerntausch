# LernTausch — Anleitung für Eltern

Diese Anleitung beschreibt, wie du LernTausch einrichtest und im Alltag benutzt.
Jedes Kind ist ein **eigener Home Assistant-Benutzer**: es meldet sich mit seinem
Konto an und sieht nur seine eigenen Daten. Du als Elternteil siehst alle Kinder
und steuerst den Ablauf.

---

## 1. Reihenfolge

Kurz gesagt: **Eine Aufgabe ist eine Frage. Eine Übung legt fest, welche Aufgaben
dein Kind bekommt. Eine Zuteilung sagt, wer welche Übung bekommt, wie lange, wofür
und ab welcher Note sie bestanden ist. Eine Belohnung ist das, was es für eine
bestandene Übung bekommt.** Mit ChoreOps wird diese Belohnung direkt in ChoreOps
gebucht.

**Übungen sind neutral:** Eine Übung gehört keinem Kind. Erst die **Zuteilung**
verbindet eine Übung mit einem Kind, einem Zeitraum, einer Belohnung und der
Note zum Bestehen. So kannst du dieselbe Übung mehreren Kindern geben, jedem mit
eigener Belohnung. Aufgaben stellst du nicht einzeln: das Kind bekommt sie
automatisch aus seiner Übung.

> **Regeln und Privilegien (Abschnitte 4 und 5) sind die ältere Variante ohne
> Übungen.** Sie gibt es weiterhin in den Einstellungen, und ohne Zuteilung
> arbeitet LernTausch noch so. Für den normalen Gebrauch brauchst du sie nicht:
> lege Aufgaben, Belohnung, Übung und Zuteilung an (Schritte 1 bis 5 unten).

```
1. Kind anlegen         (mit eigenem HA-Konto)
2. Aufgaben anlegen      (die Fragen, die das Kind beantwortet)
3. Belohnung anlegen     (Panel → Belohnungen: Name, optional ChoreOps-Belohnung)
4. Übung anlegen         (Panel → Übungen: welche Aufgaben, wie viele davon)
5. Zuteilung anlegen      (Panel → Zuteilungen: Kind, Übung, Zeitraum, Belohnung, Note)
6. Mit ChoreOps: jedes Kind einmal verbinden (Panel → Belohnungen, unten)
7. Karten ins Dashboard   (das Kind sieht seine Karte, du deine)
```

Belohnung und Zuteilung lassen sich auch in einem Schritt anlegen: Im
Zuteilungsformular einfach unter „oder neue Belohnung“ einen Namen eintragen.

---

### Übungen im Panel

*Seitenleiste → LernTausch → Übungen*

Eine Übung bringt deinem Kind gezielt einen Schwerpunkt nahe:

1. **Neue Übung**: Name (z. B. „Mathe-Woche“). Ohne Haken bei **Aktiv** pausiert die
   Übung für alle Kinder: eine laufende Runde verfällt, ohne als „nicht bestanden“ zu
   zählen. Für ein einzelnes Kind pausierst du die Zuteilung.
2. **Aufgaben finden und übernehmen**: Oben filterst du nach Fach, Klasse, Themen oder
   Sätzen, darunter stehen sofort die Treffer. **„Alle Treffer“** nimmt sie alle, auch
   Aufgaben, die später dazukommen. **„Einzeln auswählen“** nimmt nur, was du anhakst;
   dort gibt es zusätzlich eine Suche. Leere Felder schränken nicht ein.
   Schneller geht es von der Seite **Aufgaben** aus: Aufgaben anhaken oder einen Satz
   nehmen und **„Übung daraus erstellen“** drücken.
3. **Aufgaben pro Runde**, z. B. 10. Der Satz am Ende des Formulars sagt, ob die
   Aufgaben dafür reichen. **„Speichern und Kind zuteilen“** öffnet danach gleich die
   Zuteilung.
4. **Wiederholen**: „Einmal“ (nach dem Bestehen ist Schluss), „Immer wieder“
   (nach dem Bestehen startet sofort die nächste Runde) oder **täglich, wöchentlich,
   monatlich** (einmal pro Zeitraum). Bei „Wöchentlich“ wählst du den Wochentag, an dem
   eine neue Woche beginnt, bei „Monatlich“ den Tag (1–28), dazu die Uhrzeit (Standard:
   Montag 00:00). Eine Runde, die am Ende des Zeitraums nicht fertig ist, **verfällt**:
   sie zählt nicht als „nicht bestanden“, und es startet eine neue.
5. **Wartezeit nach „nicht bestanden“** in Minuten: 0 = sofort neu. Bei „Einmal“
   heißt 0: kein neuer Versuch. Beim Neustart zieht LernTausch neue Aufgaben, wenn es
   genug gibt.
6. **Bestätigung**: ob ein Elternteil jede Antwort bestätigt.

So wird gewertet:

* LernTausch zieht X Aufgaben aus den passenden – **live**, eine nach der anderen.
  **Es zählt nur der erste Versuch** einer Aufgabe.
* Am Ende der Runde steht eine **Note von 1 bis 6**: 90 % richtig oder mehr ist 1,
  70 % ist 2, 50 % ist 3, 40 % ist 4, 20 % ist 5, alles andere 6.
* Ob die Übung **bestanden** ist, entscheidet die Zuteilung (siehe unten): ihre
  Mindestnote. Ist sie erreicht, gibt es die Belohnung (mit ChoreOps gebucht).
* Eine **abgelaufene** Aufgabe gilt als nicht versucht: sie zählt nicht als falsch
  und kommt in der Runde später noch einmal.
* **Sobald es mindestens eine Zuteilung gibt, bekommt dein Kind nur noch Aufgaben aus
  seinen Übungen**, eine Übung nach der anderen (in der Reihenfolge der Liste).
  Ohne Zuteilung bleibt alles wie bisher.

### Zuteilungen im Panel

*Seitenleiste → LernTausch → Zuteilungen*

Eine Zuteilung sagt, **wer** welche **Übung** bekommt:

1. **Neue Zuteilung**: Übung, Kind, Belohnung (vorhanden oder neu), **bestanden ab
   Note** (1 = beste Note, 6 = schlechteste), **Ab / Bis** (optional: die Tage, an
   denen das Kind die Übung bekommt) und **Aktiv** (pausieren lässt die Zuteilung
   stehen, ohne sie zu löschen).
2. **Noten**: die Fach-Note deines Kindes ist der **Durchschnitt der letzten
   abgeschlossenen Übungssätze** dieses Fachs. Wie viele Läufe einfließen, steht in
   den **Optionen** des Eintrags (Standard: die letzten 10; ein leeres Feld heißt: alle).
   Ohne abgeschlossenen Übungssatz gibt es keine Note.
3. In der Liste steht je Zuteilung das Kind, die Note zum Bestehen und der Zeitraum.

> **Seit v0.20.0:** Übungen tragen nur noch die Aufgaben. „Für wen“, „bis wann“,
> „welche Belohnung“ und „ab welcher Note“ stehen in der Zuteilung. Alte Übungen
> werden beim Update automatisch umgestellt: die alten Felder werden gelesen und in
> Zuteilungen umgewandelt.

**Für Dashboards und Automationen** (seit v0.18.1):

* je Kind und Übung ein Sensor, z. B. `sensor.lerntausch_anna_mathe_woche_fortschritt` (Eintrag „LernTausch“, Kind Anna, Übung „Mathe-Woche“). Zustand:
  `not_started`, `open`, `passed`, `failed` oder `expired`; Attribute `right`, `wrong`,
  `done`, `left`, `count`, `grade`, `pass_grade`, `reward`, `retry_at`.
* Ereignisse `lerntausch_exercise_started`, `lerntausch_exercise_passed`,
  `lerntausch_exercise_failed` und `lerntausch_exercise_expired` mit `child_id`,
  `exercise_id`, `exercise` (Name), `right`, `count`, `grade`, `pass_grade`, `reward`
  usw. Damit lässt sich z. B. eine Benachrichtigung „Übung bestanden“ per Automation
  bauen.

In der Liste steht je Kind der Stand, z. B. „Anna: 6 von 10 erledigt, 5 richtig“,
darunter unter **„Verlauf“** die abgeschlossenen Runden (bestanden,
nicht bestanden, verfallen; die letzten 30 je Kind) mit ihrer Note. **„Neu starten“** verwirft eine laufende oder nicht bestandene
Runde. Gibt es für ein Kind weniger passende Aufgaben als X, steht dort ein roter
Hinweis; die Übung startet für dieses Kind erst, wenn es genug gibt.

### Belohnungen im Panel

*Seitenleiste → LernTausch → Belohnungen*

1. **Neue Belohnung**: Name eingeben (z. B. „30 Minuten Tablet“) und, mit ChoreOps,
   die **ChoreOps-Belohnung** aus der Liste. **Punkte**: leer = Preis aus ChoreOps,
   0 = geschenkt. Welche Übung sie auslöst, legt die **Zuteilung** fest; in der Liste
   steht, welche Übungen eine Belohnung geben.
2. **Kinder mit ChoreOps verbinden** (nur mit ChoreOps): für jedes Kind sein
   ChoreOps-Konto wählen und speichern.

**Jede bestandene Übung gibt ihre Belohnung einmal.** LernTausch bucht sie dann in
ChoreOps mit `approve_reward` für das ChoreOps-Konto des Kindes.

> **Seit v0.17.0:** Alte Belohnungen (Aufgaben + Belohnung) wurden beim Update
> automatisch zu je einer Belohnung und einer Übung mit genau diesen Aufgaben
> („alle richtig“, „Immer wieder“). Seit v0.20.0 gibt es dazu je eine Zuteilung
> für jedes Kind.

> **Wer bestätigt?** Seit v0.20.0 gibt es keinen fest eingetragenen Genehmiger
> mehr: **alle Elternkonten** bekommen die wartenden Anfragen, und jeder
> Elternteil bestätigt mit seinem eigenen Home Assistant-Konto. ChoreOps prüft
> dabei dieses Konto: es muss **Administrator** sein oder in ChoreOps als
> **Genehmiger dieses Kindes** eingetragen sein. In sein Protokoll schreibt
> ChoreOps den Namen dieses Kontos; eine Entscheidung ohne Konto (etwa der
> Ablauf einer Aufgabe) heißt dort „LernTausch“. Alte gespeicherte
> Genehmiger-Namen werden beim Laden gelesen und verworfen.

---

## 2. Kind anlegen

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → Kind hinzufügen*

| Feld | Was du einträgst |
|------|------------------|
| **Home Assistant-Konto des Kindes** | Wähle aus der Liste das **eigene Konto deines Kindes**. Leg es vorher unter *Einstellungen → Personen* an (der Name ist wichtig: er wird zum Namen des Kindes und zu seiner internen ID). Konten mit der Rolle „Elternkonto" sind markiert -- die kannst du hier nicht auswählen. |
| **Klassenstufe** | Klasse 1 bis 12. Das Schuljahr beginnt am 1. September, deshalb wechselt die Klassenstufe jedes Jahr im September. Die Klassenstufe korrigieren, wenn dein Kind den Jahrgang gewechselt hat. |
| **Geburtsjahr** | Das Jahr, in dem dein Kind geboren wurde. Ohne Klassenstufe: Einschulung mit 6, Schuljahr ab 1. September. Daraus wird die Klassenstufe berechnet. Ein Kind, das mit sechs Jahren eingeschult wird, ist im Schuljahr 2025/26 im zweiten Schuljahr. |
| **Schulart** | Grundschule, Mittelschule, Realschule oder Gymnasium. |

**Die Klassenstufe wird abgefragt** — seit v0.27.0 die Config names the class of
your Kind in den Settings, and LernTausch counts it up automatically every 1
September: an anchored class is raised by one per school year, so it follows
the child as long as they are at school. A child that enters school unusually
early or late or changes school corrects the class itself. Das Schuljahr
beginnt am 1. September, deshalb wechselt die Klassenstufe jedes Jahr im
September. Die Klassenstufe steht in der Karte und in den Einstellungen.

Leave the class empty, and the birth year gives it again — that is the old way
and what an entry configured before v0.27.0 still reads.

> **Ein Kind braucht ein eigenes Home Assistant-Konto.** Ohne Konto kann es sich
> nicht anmelden und sieht nichts. Das Konto wird nicht für den Internet
> freigeschaltet — ein Konto in deinem lokalen Home Assistant genügt.

### Wer darf mitsteuern?

Elternkonten mit **Administratorrechten** sind immer Eltern. Ein Elternteil
ohne Adminrechte bekommt Elternrechte, sobald du es als **Elternteil** anlegst
(*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → Elternteil
hinzufügen*). Jedes eingetragene Elternkonto darf freigeben.

**Ein Kind-Konto wird dort abgelehnt** — ein Kind ist nie Elternteil.

---

## 3. Aufgabe anlegen

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → Aufgabe hinzufügen*

| Feld | Was du einträgst |
|------|------------------|
| **Art der Aufgabe** | Mathematik, Multiple Choice oder Vokabeln. Das Formular zeigt **nur die Felder der gewählten Art**. |
| **Frage** | Die Aufgabe, die das Kind beantwortet, z. B. „7 + 5 = ?". |
| **Klassenstufe der Aufgabe** | Optional, 1–12. Nur Kinder dieser Klasse bekommen die Aufgabe. Ohne Angabe bekommt sie jedes Kind. |
| **Weitere Felder** | Je nach Art: Antwort (bei Mathematik), Antwortmöglichkeiten und die richtige Option (bei Multiple Choice), Wort und akzeptierte Antworten (bei Vokabeln). |

Bei **Mathematik** kannst du die Aufgabe auch **automatisch erzeugen** lassen —
das ist der Normalfall. Die Aufgaben passen sich der Klassenstufe deines Kindes
an: das kleine Einmaleins ab Klasse 3, Division ab Klasse 4, negative Ergebnisse
und Dezimalzahlen ab Klasse 8, Prozente ab Klasse 10.

**Antworten werden wie in Deutschland gelesen:** „2,5" (Dezimalkomma),
„1.234,56" (Tausenderpunkt) und „12 kg" (mit Einheit) gelten.

---

## 4. Regel anlegen (ältere Variante, ohne Übungen)

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → Regel hinzufügen*

| Feld | Was du einträgst |
|------|------------------|
| **Freischaltetes Privileg** | Der Name dessen, was das Kind gewinnt, z. B. „Tablet" oder „Fernseher". |
| **Aufgaben** | Die Aufgaben, deren Lösung das Privileg freischaltet (mehrere möglich). |
| **Maximale Versuche** | Wie viele Fehlversuche erlaubt sind, bevor eine Sperre greift. |
| **Ablauf der Herausforderung** | Wie lange die Aufgabe offen bleibt (Minuten). |
| **Sperre** | Wie lange das Kind nach zu vielen Fehlversuchen gesperrt wird (Minuten). |

**Ohne Aufgaben in der Regel gibt es kein Privileg.** Lege zuerst Aufgaben an —
im Formular sind sie auswählbar.

> **Wichtig:** Die Aufgaben der Regel müssen auch **angelegt** sein (Schritt 3),
> nicht nur in der Regel genannt werden. Nur dann bekommt das Kind diese Aufgabe
> und schaltet damit das Privileg frei.

---

## 5. Prämie anlegen (ältere Variante, optional)

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → Prämie hinzufügen*

Eine Prämie sagt, **was** mit dem Privileg passiert: welches Gerät geschaltet
wird und welche Aktion läuft. Ohne Prämie passiert nichts am Gerät — das
Privileg wird nur freigeschaltet.

| Feld | Was du einträgst |
|------|------------------|
| **Privileg** | Das Privileg aus Schritt 4 (auswählbar). |
| **Entität** | Das Gerät, das geschaltet wird (auswählbar, nur Schalter, Lampen, Zahlen, Auswahlfelder, Szenen und Skripte). |
| **Aktion** | Einschalten, Ausschalten, Wert setzen, Option wählen, Szene oder Skript starten. |
| **Wert** | Nur bei „Wert setzen" und „Option wählen": etwa die Minuten für einen Zahlenhelfer. |
| **Gegenaktion** | Optional: die Aktion, die läuft, wenn die Aufgabe abgelehnt oder abgelaufen ist (z. B. wieder ausschalten). |

**Die Aktion läuft erst nach deiner Freigabe.** Beantwortet das Kind eine
Aufgabe richtig, wartet die Antwort auf deine Bestätigung; erst dann läuft die
Aktion der Prämie. Lehnt du ab oder läuft die Aufgabe ab, läuft nur die
Gegenaktion, falls du eine angegeben hast.

> **Wichtig:** Eine Prämie gehört zu genau einem Privileg — für dasselbe
> Privileg gibt es nur eine Prämie. Und sie braucht eine Regel, die dieses
> Privileg freischaltet; steht sie ohne Regel da, meldet LernTausch das als
> Hinweis und führt sie nicht aus.

---

## 6. Im Alltag

### Die Karten

Es gibt **zwei Karten**: eine für das Kind und eine für die Eltern.

**So kommt eine Karte aufs Dashboard** (Home Assistant 2026.12):

1. Das Dashboard öffnen, oben rechts auf den **Stift** tippen.
2. **Karte hinzufügen** wählen.
3. Entweder Reiter **„Nach Karte“**: **LernTausch** ins Suchfeld tippen und
   **LernTausch – Kind** oder **LernTausch – Eltern** antippen.
4. Oder Reiter **„Nach Entität“**: den Namen des Kindes suchen (z. B.
   „Anna Status“) und antippen. Unter **Community** stehen dann
   **LernTausch – Kind - Anna** (schon auf Anna eingestellt) und
   **LernTausch – Eltern**. Antippen, fertig.
5. Bei der Kinderkarte im Feld **Kind** den Namen wählen (oder
   **Automatisch** lassen, siehe unten), dann **Speichern** und oben **Fertig**.

> **„Bubble Card“ ist keine LernTausch-Karte.** Hast du Bubble Card aus dem
> Marketplace installiert, schlägt sie unter „Nach Entität“ für *jeden*
> Sensor eine eigene Schaltfläche vor, also auch für „Familie Anna Status“.
> Diese Karte zeigt nur den Rohwert des Sensors (z. B. `idle`) und kennt
> keine Kinder, Aufgaben oder Freigaben; deshalb gibt es dort auch nichts
> LernTausch-Eigenes einzustellen. Nimm stattdessen **LernTausch – Kind**
> oder **LernTausch – Eltern**. Eine schon angelegte Bubble Card kannst du
> einfach löschen.

Entitätsnamen tippst du dabei nirgends.

**Die Kinderkarte** (`LernTausch – Kind`) kommt auf das Dashboard des Kindes
(meist ein Tablet). Im Feld **Kind** stehen die Namen deiner Kinder:

- **Automatisch (das angemeldete Kind)**, die Voreinstellung: Meldet sich ein
  Kind mit seinem eigenen Konto an, zeigt die Karte immer dieses Kind. Für
  das Tablet des Kindes ist das alles, was du einstellen musst. Hast du nur
  ein Kind, zeigt die Karte es auch auf deinem Elternkonto.
- **Ein Name**: Die Karte zeigt dieses Kind, wenn ein Elternkonto sie
  ansieht (z. B. auf deinem Handy). Ein angemeldetes Kind sieht trotzdem
  immer nur sich selbst.

Weiß die Karte nicht, welches Kind gemeint ist, sagt sie das in einem Satz
(„Welches Kind soll diese Karte zeigen?“), statt eine leere Karte mit
„Alles erledigt“ zu zeigen. Das gilt auch für eine Karte, deren Entität es
nicht gibt. Die Karte zeigt:

- **Level**, **Punkte** und die **Serie** (🔥 Tage in Folge) des Kindes,
- den **Fortschrittsbalken** zum nächsten Level,
- die **offene Aufgabe** — bei Multiple Choice als große **Kacheln** mit den
  Antwortmöglichkeiten, sonst als Zahlenfeld,
- was der Ablauf gerade erwartet: „Deine Antwort wartet auf die Freigabe",
  „Die Aufgabe ist abgelaufen", „Gesperrt bis …" mit Countdown oder
  „Alles erledigt",
- die **Übung** des Kindes („6 von 10 geschafft") und das, was sie bringt,
- die **Abzeichen**, die das Kind verdient hat.

Das Kind meldet sich mit seinem **eigenen** Home Assistant-Konto an und sieht
nur seine Karte — nicht die der Geschwister.

**Unsere Empfehlung: ein eigenes Home Assistant-Konto pro Kind.** Nur dann
weiß LernTausch, wer vor dem Bildschirm sitzt: Ein Kind-Konto sieht nur die
eigene Karte, kann die eigene Klasse nicht ändern und sich keine Aufgaben
selbst geben. Ein gemeinsames Konto für alle Kinder (oder das Elternkonto auf
dem Tablet) hebelt diese Trennung aus.

**Optional: PIN.** Wenn du der Karte eine PIN gibst, wird sie erst nach der
Eingabe gelesen — das Gate schützt die Daten, nicht nur die Anzeige. Die PIN
ist **kein Recht** und **kein Ersatz für eigene Konten**: sie steht im
Dashboard-YAML der Karte im Klartext und schützt nicht gegen ein Kind, das in
den Karteneinstellungen oder den Entwicklerwerkzeugen nachschaut. Sie
verhindert nur, dass am gemeinsamen Tablet versehentlich mitgelesen wird.

### Punkte, Level und Abzeichen

Für jede **richtige** Antwort gibt es Punkte. Daraus wird das **Level**, und
der Fortschrittsbalken zeigt, wie weit das Kind zum nächsten Level ist. Die
**Serie** zählt die Tage in Folge, an denen das Kind gearbeitet hat — sie
wächst, aber sie **nimmt nichts weg**: ein Tag ohne Aufgabe beginnt eine neue
Serie, keine Strafe.

**Abzeichen** sind Meilensteine: die erste Aufgabe, zehn Aufgaben, fünfzig
Aufgaben, zehn richtige Antworten, drei Tage in Folge, sieben Tage in Folge,
Level 5 und eine perfekte Übung (alle Aufgaben im ersten Versuch).

> **Wichtig:** Die Punkte gibt es **erst nach der Freigabe**. Eine richtige
> Antwort, die auf deine Bestätigung wartet, zählt erst, wenn du sie
> freigibst. Eine abgelehnte Antwort zählt gar nicht. Und: es wird **nichts
> nachgerechnet** — ein Kind, das schon da war, startet bei 0 Punkten.

Die Werte stellst du in **Einstellungen → Geräte & Dienste → LernTausch →
Konfigurieren** ein: Punkte je richtiger Antwort, Bonus für den ersten
Versuch, Serienbonus, Tagesziel und ein Schalter für die Abzeichen.

### Der Fortschritt in einer Kachel

Statt der ganzen Karte kannst du den Fortschritt eines Kindes auch klein in
eine **Kachelkarte** hängen, z. B. auf dem Eltern-Dashboard. Kachelkarte
anlegen, als Entität den **Status** des Kindes wählen (in der Liste steht
darunter „LernTausch-Eintrag ▸ Anna“), dann unter **Features → Feature
hinzufügen** den Eintrag **LernTausch** wählen.

> **Wie die Entitäten heißen:** Home Assistant setzt den Namen deines
> LernTausch-Eintrags und den des Kindes zusammen. Heißt der Eintrag
> „LernTausch“, ist der Status von Anna `sensor.lerntausch_anna_status`, die
> Klasse `number.lerntausch_anna_klassenstufe` und der Knopf
> `button.lerntausch_anna_herausforderung_anbieten`. Die genauen Namen stehen
> unter **Einstellungen → Geräte & Dienste → LernTausch → Entitäten**. Ein
> kurzes `sensor.anna_status`, wie es in älteren Anleitungen stand, gibt es
> nicht.

In YAML (Eintrag „LernTausch“):

```yaml
type: tile
entity: sensor.lerntausch_anna_status
features:
  - type: custom:lerntausch-progress
```


Das Feature zeigt die Phase in Worten, die Versuche und bis wann die Aufgabe
offen ist. Bei einer Kachel für eine andere Entität zeigt es nichts. Eine
**Mushroom-Vorlagenkarte** (aus dem Marketplace) nimmt das Feature genauso in
ihre `features:`-Liste.

**Fertige Dashboards** zum Einfügen (Eltern, Kind-Tablet, Mushroom) liegen in
[`beispiele/`](beispiele/README.md).

### Die Elternkarte

Die Karte **LernTausch – Eltern** (Typ `custom:lerntausch-parent-card`) kommt
auf dein eigenes Dashboard. Sie braucht **keine Auswahl**: sie spricht für
alle Kinder des Eintrags. Sie zeigt

- die **offenen Freigaben** — die Antworten, die auf deine Bestätigung warten,
  **je Kind gruppiert**, mit der Frage, der gegebenen Antwort, den Versuchen,
  dem Zeitpunkt und dem Hinweis, **was die Freigabe auslöst** (den Namen der
  Belohnung),
- **alle Kinder** mit Level, Punkten, Serie, dem Stand der Übung, den Tasks
  der Woche und dem Knopf *Übungen verwalten*, der ins Panel auf die Seite „Übungen“ führt.
  Aufgaben stellst du nicht einzeln: das Kind bekommt sie automatisch aus der Übung,
  die ihm per Zuteilung zugewiesen ist.

Bei jeder wartenden Antwort stehen zwei Knöpfe:

| Knopf | Was passiert |
|-------|--------------|
| **Freigeben** | Die Antwort gilt als bestätigt: das Privileg wird freigeschaltet, eine Prämie dahinter läuft — und das Kind bekommt seine Punkte. |
| **Ablehnen** | Die Antwort bleibt als Ergebnis erhalten, aber das Privileg wird **nicht** freigeschaltet. |

Oben über der Liste steht **„Alle freigeben"** — damit bestätigst du mehrere
Antworten in einem Durchgang.

> Ist dein Konto kein Elternkonto, sagt die Karte das in einem Satz: „Diese
> Karte ist für Elternkonten." Sie zeigt dir dann keine Daten.

```yaml
type: custom:lerntausch-parent-card
```

### Das Privileg freischalten

Hat das Kind die Aufgabe richtig gelöst, meldet die Karte **„Privileg
freigeschaltet"**. Du schaltest das Privileg in der Realität frei (z. B. das
Tablet). LernTausch merkt sich das Privileg am Kind, bis du es zurücksetzt.

### Sperre

Nach zu vielen Fehlversuchen wird das Kind gesperrt. Die Sperre steht in der
Karte, und du setzt sie zurück:

*Aktionen → LernTausch → Sperre zurücksetzen* → Kind wählen.

**Die Sperre wird länger.** Wer immer wieder falsch antwortet, ist beim
nächsten Mal länger gesperrt — jede Sperre verdoppelt sich (höchstens ein
Tag). Das Zurücksetzen beendet auch diese Steigerung: danach gilt wieder die
von dir eingestellte Sperrdauer.

### Die Klasse passt sich an

Zwei richtige Antworten **in Folge** heben die Klasse um eine Stufe, zwei
falsche senken sie um eine Stufe. Eine richtige und eine falsche Antwort
lassen die Klasse stehen. Das ist ein Punktekonto am Kind: es bleibt erhalten,
auch wenn der Verlauf der Aufgaben irgendwann gekürzt wird.

Die Aufgaben, die du in LernTausch angelegt hast, bleiben dabei erreichbar —
die Anpassung betrifft die **zusätzlich erzeugten** Aufgaben, nicht deine
eigenen.

### Benachrichtigungen

LernTausch schickt Benachrichtigungen an die `notify.*`-Dienste deines
Home Assistant (zum Beispiel an die App deines Handys). Je nach Kind und Phase
gibt es „du hast eine offene Aufgabe" oder — für Eltern — „gesperrt" und
„zuletzt beantwortet". Zu **Übungen** bekommt das Kind Start, „geschafft“ (mit
Belohnung), „nicht geschafft“ (mit dem nächsten Anlauf) und „abgelaufen“; die Eltern
bekommen das Ergebnis ohne Namen. Der Schalter „Benachrichtigung: Übung“ in den
Einstellungen schaltet das je Kind und Elternteil ab. Die Texte kommen in der Sprache,
die in Home Assistant eingestellt ist (Deutsch oder Englisch).

---

## 7. Werkzeuge für Eltern

| Aktion | Wo | Wofür |
|--------|-----|--------|
| **Nächste Aufgabe starten** | Aktionen → LernTausch | Die nächste Aufgabe der laufenden Übung starten, auch wenn das Kind sie sich selbst holen kann. |
| **Prämie anfordern** | Aktionen → LernTausch | Eine Prämie anfordern: das Kind bekommt die Aufgabe des Privilegs (siehe unten). |
| **Klassenstufe setzen** | Aktionen → LernTausch | Die Klasse korrigieren, wenn dein Kind den Jahrgang gewechselt hat. Since v0.27.0 the class counts itself up every 1 September, so the action corrects the running school year only — the next time du storest the child, its class of today is written again. |
| **Sperre zurücksetzen** | Aktionen → LernTausch | Eine Sperre aufheben. |
| **Kind mit HA-Benutzer verknüpfen** | Aktionen → LernTausch | Ein Kind einem eigenen Home Assistant-Konto zuordnen, ohne das Kind neu anzulegen. |
| **Zustand reparieren** | Aktionen → LernTausch | Die gespeicherten Daten prüfen und reparieren, falls etwas kaputt ist. |
| **Konfiguration exportieren** | Aktionen → LernTausch | Die Konfiguration des Eintrags als Dokument (JSON oder CSV) holen. |
| **Konfiguration importieren** | Aktionen → LernTausch | Ein solches Dokument wieder einlesen. |
| **Globale Einstellungen** | Konfigurieren → Einstellungen | Gültigkeit der Aufgaben, Versuche, Sperre und Aufbewahrung der Ergebnisse — **Vorgaben**; eine Regel mit eigenen Werten gewinnt. |
| **Die Konfigurationsseite** | Einstellungen → Geräte & Dienste → LernTausch | Kinder, Aufgaben und Regeln auf einen Blick — nur lesend (siehe unten). |

### Prämie anfordern

*Aktionen → LernTausch → Prämie anfordern*

Manchmal soll eine Prämie **jetzt** laufen: das Kind hat etwas fertig, es
steht eine Belohnung an, oder eine Automatisierung soll etwas anstoßen. Dann
forderst du sie an:

| Feld | Was du einträgst |
|------|------------------|
| **Kind** | Das Kind, dem die Aufgabe gestellt wird (auswählbar). |
| **Privileg** | Das Privileg aus Schritt 4. |
| **Grund** | Optional: warum. Der Grund steht in der Meldung, die LernTausch danach abgibt. |

LernTausch stellt dem Kind **genau eine** Aufgabe — die Aufgabe, die zu diesem
Privileg gehört. Das Kind löst sie, du bestätigst die Antwort, und danach meldet
LernTausch das Ergebnis als **Ereignis** auf dem Home Assistant-Bus:
`lerntausch_reward_granted` (freigegeben) oder `lerntausch_reward_denied`
(abgelehnt). Eine Automatisierung kann darauf reagieren.

Das Privileg muss zu einer **Regel** des Eintrags gehören; gibt es keine
Regel dafür, lehnt LernTausch die Anfrage ab und nennt die Privilegien, die es
kennt.

> **Wichtig:** Eine Anfrage ist keine Freigabe. Erst deine Bestätigung der
> Antwort schaltet das Privileg frei und löst die Prämie aus (Schritt 6,
> „Das Privileg freischalten"). Ohne Regel gibt es keine Aufgabe.

### Die Konfigurationsseite

*Einstellungen → Geräte & Dienste → LernTausch*

Dort gibt es eine eigene Seite für LernTausch. Sie zeigt **auf einen Blick, was
der Eintrag eingerichtet hat** — ohne dass du jedes einzelne Formular öffnen
musst:

| Abschnitt | Was drinsteht |
|-----------|---------------|
| **Kinder** | Name, Konto, Klasse, Geburtsjahr, Schulart |
| **Aufgaben** | Die Frage, die Art, die Klasse |
| **Regeln** | Das Privileg, die Aufgaben, die Versuche, die Gültigkeit, die Sperre, ob ein Elternteil bestätigen muss |
| **Prämien** | Welche Entität zu welchem Privileg gehört und was mit ihr passiert |
| **ChoreOps-Zuordnungen** | Welches Kind zu welchem ChoreOps-Nutzer gehört und welche Belohnung |
| **ChoreOps-Prämien** | Welche ChoreOps-Belohnung welches Privileg erfüllt (und was sie kostet) |
| **Elternteile** | Das Konto, sein Benachrichtigungsziel und seine Schalter |
| **Hinweise** | Was beim letzten Laden repariert oder bemängelt wurde |

Die Seite ist **nur lesend**. Geändert wird weiterhin über die Formulare der
Unterpunkte (*Konfigurieren → Kind hinzufügen*, *Aufgabe hinzufügen*,
*Regel hinzufügen*, *Prämie hinzufügen*, *ChoreOps-Zuordnung hinzufügen*,
*ChoreOps-Prämie hinzufügen*, *Elternteil hinzufügen*) — dort liegen auch die
ganzen Einstellungen. Die Seite zeigt dir nur, **was** konfiguriert ist.

> **Wichtig:** Die Seite gehört einem Elternteil. Ein Kind sieht dort nichts.
> Fehlt in deinem Home Assistant die Integration `panel_custom`, gibt es die
> Seite nicht — LernTausch läuft trotzdem.

> **Neu laden** liest die Seite frisch ein. Läuft das Lesen einmal fest (zum
> Beispiel, weil die Verbindung gerade steht), endet es nach zehn Sekunden mit
> einem Hinweis — und der Knopf bleibt bedienbar, sodass du es einfach noch
> einmal versuchen kannst.

### Exportieren und importieren

*Aktionen → LernTausch → Konfiguration exportieren* (und → *Konfiguration
importieren*)

Der Export holt die **Konfiguration** des Eintrags als **Dokument**: die
Kinder, die Aufgaben und die Regeln. Zwei Formen stehen zur Wahl:

| Format | Wofür |
|--------|-------|
| **JSON** | Die kanonische Form — zum Weitergeben und zum Einlesen. |
| **CSV** | Eine flache Tabelle (ein Satz pro Zeile) — zum Anschauen in einem Tabellenprogramm. |

Der Import liest ein solches Dokument wieder ein. Was das Dokument nennt, wird
angelegt oder aktualisiert; was es **nicht** nennt, bleibt stehen — ein
Import löscht nichts. Eine Regel, die eine unbekannte Aufgabe nennt, wird
abgelehnt.

**Was das Dokument nicht mitnimmt:**

| Nicht im Dokument | Warum |
|-------------------|-------|
| **Den Fortschritt der Kinder** | Keine offenen Aufgaben, keine Ergebnisse, keine freigeschalteten Privilegien. Das gehört einem frischen Eintrag nicht. |
| **Die Klassenstufe of a child that names none** | Without a class in den Settings follows it from the birth year — a class the settings name stays in the document, with its anchor school year, so it keeps counting up every 1 September. |
| **Eltern-, Prämien- und ChoreOps-Einträge** | Sie nennen Konten, Geräte und Dienste *dieser* Installation. |

> **Wichtig:** Ein umgezogenes Setup muss seine **Konten neu verknüpfen** (die
> Konto-IDs gehören zur alten Installation) und die **ChoreOps-Zuordnung neu
> anlegen** (Schritt 10). Die Aufgaben und Regeln dagegen kannst du
> unverändert mitnehmen.

### Aufgaben austauschen (wie bei Anki)

*Aktionen → LernTausch → Aufgaben exportieren* (und → *Aufgaben importieren*)

Hier geht es **nur um Aufgaben**. Du kannst einen Aufgabenstapel in einer
Tabelle schreiben (Zahl, Auswahl, Kurzantwort oder Lückentext wie
`{{c1::Berlin}} ist die Hauptstadt von Deutschland.`) und ihn einlesen. Jede
Aufgabe braucht **genau eine eindeutig prüfbare Lösung**. Ein Stapel mit einer
mehrdeutigen Aufgabe wird ganz abgelehnt, und die Meldung nennt alle Probleme.
Mit **Nur prüfen** testest du eine Datei, ohne etwas zu schreiben. Das Format
und Beispiele stehen in [task-format.md](task-format.md).

### Bilder zu Aufgaben

*Konfigurationsseite → Aufgaben → Spalte „Bild“*

„Bild hochladen“ hängt ein Bild (PNG, JPEG, WebP oder GIF, bis 2 MB) an eine
Aufgabe; das Kind sieht es in seiner Karte über der Frage. „Bild entfernen“
nimmt es wieder weg. Die Bilder liegen unter `/config/www/lerntausch/` und sind
wie alles unter `www` ohne Anmeldung abrufbar: nimm keine privaten Fotos.

### Aufgabensätze

*Konfigurationsseite → Aufgaben → „Aufgabensätze“*

Ein Aufgabensatz ist ein **Ordner für Aufgaben**. Welches Kind übt, legst du allein
unter **„Zuteilungen“** fest (seit v1.3.0).

**Übungen von vor v1.3.0** geben beim Update keinem Kind mehr Aufgaben als vorher. Eine
Übung, bei der die Häkchen der Kinder an den Sätzen noch einen Unterschied machen,
behält sie und trägt einen Hinweis. Sobald du sie bearbeitest und speicherst, zählt
auch bei ihr nur noch die Zuteilung.

#### Ohne Übungen: Kinder an den Sätzen anhaken

Solange es noch gar keine Übung gibt (oder eine alte mit Hinweis), zeigt die Tabelle
der Sätze Häkchen für die Kinder. Dann gilt: **Ein Kind bekommt genau die Aufgaben der
aktiven Sätze, die bei ihm angehakt sind.** Eine Aufgabe ohne Satz bekommt
niemand. Beim Update landen alle Aufgaben, die noch in keinem Satz waren, im
Satz **„Allgemein“** für alle Kinder; es ändert sich also nichts, bis du
umstellst.

Die Tabelle zeigt die Sätze als Zeilen und die Kinder als Spalten:

* **Haken beim Kind**: das Kind bekommt diesen Satz. **„Alle (auch neue
  Kinder)“** hakt jedes Kind an, auch später angelegte.
* **Aktiv**: pausiert den ganzen Satz (z. B. in den Ferien).
* **An Klasse anpassen**: an = nur Aufgaben passend zur Klasse des Kindes
  (±1), aus = alle Aufgaben des Satzes, egal welche Klasse.
* Im Spaltenkopf steht je Kind „Aufgaben im Satz / davon passend“.
* „Ohne Satz“ zeigt Aufgaben, die gerade niemand bekommt.

So gehst du vor:

1. „Neuer Aufgabensatz“: Name, „Aktiv“, „An Klasse anpassen“, „Speichern“.
   Dann in der Tabelle die Kinder anhaken.
2. In der Aufgabentabelle mit Suche und Filtern (Fach, Klasse, Sprache, Satz)
   die passenden Aufgaben finden, ankreuzen (oder „Alle … Treffer auswählen“),
   oben den Satz wählen und „Zum Satz hinzufügen“.
3. Unter „Was übt jedes Kind“ siehst du je Kind seine Sätze und die Zahl der
   Aufgaben; „Zeigen“ filtert die Tabelle auf genau diese Aufgaben.

**Ausnahmen:** Soll ein Kind einzelne Aufgaben aus seinen Sätzen nicht
bekommen, kreuze sie an, wähle oben das Kind und drücke „Für Kind
ausblenden“. Unter „Was übt jedes Kind → Ausgeblendet“ holst du sie mit
„Wieder einblenden“ zurück. Die früheren Filter am Kind (Erlaubt/Gesperrt,
Aufgaben und Themen) wurden beim Update in solche Ausnahmen umgewandelt und
stehen nicht mehr im Kinder-Formular unter *Einstellungen*.

**Rechenaufgaben:** Passt aus den Sätzen eines Kindes gerade nichts, erzeugt
LernTausch Rechenaufgaben seiner Klasse. Der Schalter „Wenn nichts passt:
Rechenaufgaben erzeugen“ beim Kind schaltet das ab.

**Neue Aufgaben** landen immer in einem Satz: beim Import im Satz mit dem
Deck-Namen der Datei, sonst in „Allgemein“; unter „Neue Aufgaben … kommen in“
wählst du für Import und KI-Generator einen festen Satz (die Wahl bleibt
gespeichert). Auch Aufgaben aus *Einstellungen* und aus dem Katalog kommen in
„Allgemein“.

### Aufgaben löschen

Aufgaben ankreuzen und „Löschen“ drücken, oder „Löschen“ in der Zeile einer
Aufgabe. Es kommt immer erst eine Rückfrage mit den Regeln, die die Aufgaben
nutzen. Gelöschte Aufgaben verschwinden auch aus Regeln, Sätzen und den Ausnahmen
der Kinder; eine Regel ohne verbleibende Aufgabe wird mit gelöscht.

### Aufgaben mit KI generieren

*Konfigurationsseite → Aufgaben → „Aufgaben mit KI generieren“*

1. Einmalig: in Home Assistant eine KI mit „AI Task“ einrichten, z. B.
   *Einstellungen → Geräte & Dienste → Ollama → AI Task hinzufügen*.
2. Entität, Fach, Klasse, Anzahl, Sprache und Aufgabenarten wählen und einen
   Wunsch schreiben, etwa „Bayern, Bruchrechnung, Kapitel 4“.
3. „Generieren“. Jeder Vorschlag wird wie ein Import geprüft (genau eine
   eindeutige Lösung, keine Dubletten). Was durchfällt, steht unter der
   Vorschau mit Grund.
4. Vorschläge abwählen, die du nicht willst, dann „Übernehmen“ – oder „Neu
   generieren“. Erst „Übernehmen“ speichert. Die Aufgaben tragen den Tag `ki`.

Die KI sucht nicht im Internet. LernTausch gibt ihr einen groben Lehrplan-Rahmen
je Fach und Klasse mit; den Lehrplan deines Landes oder ein Buchkapitel nennst
du im Wunsch. Prüfe die Fakten in der Vorschau trotzdem kurz.

---

## 8. Was die Rechte bedeuten

| Rolle | Wer ist das | Was er darf |
|-------|-------------|-------------|
| **Kind** | Ein Home Assistant-Benutzer, der einem eingeschriebenen Kind zugeordnet ist | Nur die eigene Karte, die eigene Aufgabe beantworten |
| **Elternteil** | Ein Home Assistant-Benutzer mit Administratorrechten oder als Elternteil angelegt | Alle Kinder sehen, Aufgaben stellen, Klassen und Sperren ändern |

Ein Kind kann **nicht** seine eigene Sperre aufheben, seine Klasse setzen oder
die Aufgabe eines Geschwisters beantworten — auch nicht über die Aktionen.

---

## 9. Wenn etwas nicht geht

| Symptom | Ursache und Abhilfe |
|----------|---------------------|
| Die Karte zeigt „nicht angemeldet" oder „unauthorized" | Das Kind hat **kein** HA-Konto oder es ist keinem Kind zugeordnet. Prüfe: *Konfigurieren → Kind ändern* → Feld „Home Assistant-Benutzer des Kindes". |
| Das Kind sieht die Karte eines Geschwisters | Die Karte ist noch auf das falsche Kind eingestellt — im Karten-Editor das Kind wählen. |
| Die Elternkarte bleibt leer | Das Konto ist kein Elternkonto (weder Administrator noch als Elternteil angelegt). Die Karte sagt das in einem Satz. |
| Die Punkte bleiben bei 0 | Punkte gibt es erst nach der Freigabe, und es wird nichts nachgerechnet — ein Kind, das schon da war, startet bei 0. |
| Eine Aufgabe lässt sich nicht speichern | Der Name ist schon vergeben. Nimm einen anderen Namen oder ändere das Kind. |
| Eine Regel lässt sich nicht speichern | Mindestens eine Aufgabe muss ausgewählt sein (lege zuerst Aufgaben an), und das Privileg darf nicht schon durch eine andere Regel vergeben sein. |
| Das Privileg wird nie freigeschaltet | Die Regel nennt Aufgaben, die das Kind nie bekommt. Lege die Aufgaben **als Aufgaben-Subentry** an (nicht nur in der Regel) oder prüfe, ob die Aufgabe in der Klassenstufe des Kindes liegt. |
| LernTausch meldet `kidschores_detected` | Es ist noch ein **KidsChores**-Eintrag geladen. LernTausch spricht nur mit ChoreOps. Richte **ChoreOps** ein — beim Einrichten importiert ChoreOps die alten Speicherschlüssel von KidsChores. Den alten KidsChores-Eintrag kannst du danach in Home Assistant entfernen. |
| LernTausch meldet `choreops_version_unsupported` | Dein ChoreOps ist **älter als 1.6.0**. Aktualisiere ChoreOps auf **1.6.0 oder neuer** — das ist die Version, gegen die die Brücke gebaut ist. Lade danach den LernTausch-Eintrag neu. |
| Nach einem Update passt etwas nicht | Nach einem Update lädt Home Assistant den Python-Code neu — **starte Home Assistant neu** (ein „Konfiguration neu laden" reicht nicht, weil der Code der Integration sonst im Speicher bleibt). |

---

## 10. ChoreOps-Zuordnung anlegen (optional)

### Die drei Schritte

Die ChoreOps-Anbindung besteht aus drei Schritten:

1. **ChoreOps installieren und einrichten** — du brauchst **ChoreOps ab Version
   1.6.0**. Das ist die Version, gegen die die Brücke gebaut und geprüft ist.
2. **Zuordnung anlegen** (dieser Schritt) — damit weiß LernTausch, welches Kind
   in ChoreOps welches ist und welche ChoreOps-Belohnung zu welchem Privileg
   gehört.
3. **Die Brücke läuft** (Schritt 11) — das Kind fordert die Belohnung in
   ChoreOps an, LernTausch stellt die Aufgabe, und deine Bestätigung geht
   zurück an ChoreOps.

> **Wichtig:** **KidsChores wird nicht mehr angebunden.** LernTausch spricht
> nur noch mit ChoreOps. ChoreOps ist der offizielle Nachfolger von
> KidsChores und bringt eine eigene Migration mit: beim Einrichten importiert
> ChoreOps die alten Speicherschlüssel von KidsChores. Richte deshalb zuerst
> ChoreOps ein, lass die Migration laufen und lege danach die Zuordnung an.

### Die Zuordnung anlegen

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → ChoreOps-Zuordnung hinzufügen*

**Nur sichtbar, wenn ChoreOps installiert ist.** Die Zuordnung sagt LernTausch,
welches Kind in ChoreOps welches ist und welche ChoreOps-Belohnung zu welchem
Privileg gehört. Löst das Kind die Belohnung in ChoreOps ein, stellt LernTausch
die Aufgabe; nach eurer Entscheidung meldet LernTausch Freigabe oder Ablehnung
an ChoreOps zurück.

| Feld | Was du auswählst |
|------|------------------|
| **Kind** | Das Kind aus Schritt 2 (auswählbar). Ein Kind hat höchstens **eine** Zuordnung. |
| **Privileg** | Das Privileg aus Schritt 4 (auswählbar). |
| **ChoreOps-Instanz** | Nur wenn mehrere ChoreOps-Instanzen eingerichtet sind: die, in die die Zuordnung zeigen soll. |
| **ChoreOps-Nutzer** | Das ChoreOps-Konto des Kindes. |
| **ChoreOps-Belohnung** | Die ChoreOps-Belohnung, die das Privileg freischaltet. |
| **Kosten** | Optional: die Punkte, die die Belohnung in ChoreOps kostet — etwa **0** für eine geschenkte Belohnung. |
| **Bonus** | Optional: der ChoreOps-Bonus, den eine richtige, freigegebene Aufgabe ohne Belohnungsbezug bringt („Lernen bringt Punkte"). Ohne Auswahl gibt es keinen Bonus. |

Kind, Privileg, ChoreOps-Nutzer, Belohnung und Bonus sind **Auswahllisten**:
LernTausch liest die Namen aus den Entitäten der gewählten ChoreOps-Instanz.
Ein Name, den ChoreOps nicht kennt, wird abgelehnt. Ein Genehmiger wird nicht
mehr eingetragen: Alle Eltern des Eintrags bestätigen in ihrem eigenen Namen,
und ChoreOps schreibt den Namen des entscheidenden Kontos ins Protokoll (beim
Ablauf „LernTausch").

> **Wichtig für die Rückmeldung:** ChoreOps prüft beim Melden selbst, ob das
> Home-Assistant-Konto des entscheidenden Elternteils in ChoreOps als Approver
> verknüpft ist. Fehlt diese Verknüpfung, bleibt die Entscheidung in LernTausch
> gültig, ChoreOps erhält sie aber nicht — LernTausch meldet dann
> `choreops_link_broken`.

> **Wichtig:** Die Zuordnung ist eine **Einstellung**, keine Freigabe: sie gibt
> niemandem Rechte und sie steht nicht in den gespeicherten Daten des Kindes.
> Was mit der Belohnung passiert, entscheidet die ChoreOps-Brücke (Schritt 11).

### 10.1 Eine ChoreOps-Prämie anlegen (optional)

*Einstellungen → Geräte & Dienste → LernTausch → Konfigurieren → ChoreOps-Prämie hinzufügen*

**Nur sichtbar, wenn ChoreOps installiert ist.** Die ChoreOps-Prämie sagt:
*welche Belohnung aus ChoreOps* das Privileg erfüllt. Damit bekommt das Kind
die Belohnung dort, wo du sie ohnehin verwaltest — statt sie in LernTausch
selbst zu vergeben.

| Feld | Was du auswählst |
|------|------------------|
| **Privileg** | Das Privileg aus Schritt 4 (auswählbar). Ein Privileg hat höchstens **eine** ChoreOps-Prämie. |
| **ChoreOps-Instanz** | Nur wenn mehrere ChoreOps-Instanzen eingerichtet sind: die, aus der die Belohnung kommt. |
| **ChoreOps-Belohnung** | Die Belohnung, die das Privileg erfüllt. |
| **Kosten** | Optional: die Punkte, die die Belohnung kostet — etwa **0** für eine geschenkte Belohnung. |

**Wann passiert was?** Wird das Privileg freigeschaltet, ruft LernTausch in
ChoreOps `approve_reward` auf — eine **direkte Genehmigung**, denn dein Wort in
LernTausch vergibt die Belohnung; ein vorheriges Einlösen (`redeem_reward`)
wäre ein zweiter, unnötiger Schritt. Den Nutzer nimmt LernTausch aus der Zuordnung (Schritt 10) und den Namen des
entscheidenden Elternkontos aus deinem Home Assistant; steht das
Privileg in einer **anderen** ChoreOps-Instanz als die Zuordnung, findet
ChoreOps die Namen dort nicht — LernTausch meldet das als Hinweis
(`choreops_reward_entry_mismatch`) und ruft ChoreOps nicht an.

> **Geschenkte Belohnungen:** Die Kosten `0` (oder ein anderer Wert als der
> Preis in ChoreOps) kommen direkt mit der Genehmigung an. Deshalb prüft
> ChoreOps den Preis erst mit deinem Wert — ein Kind ohne Punkte bekommt eine
> geschenkte Belohnung trotzdem.

> **Wichtig:** Deine Freigabe in LernTausch bleibt immer bestehen — auch wenn
> ChoreOps nicht antwortet. Du bekommst stattdessen einen **Reparatur-Hinweis**
> (`choreops_link_broken`).

> **Nicht doppelt genehmigen:** Eine Belohnung, die das Kind **in ChoreOps**
> angefordert hat, ist über die Brücke schon genehmigt. Sie wird deshalb **nicht**
> noch einmal genehmigt, sonst zahlte das Kind zweimal.

---

## 11. So läuft die ChoreOps-Brücke

Mit der Zuordnung aus Schritt 10 ist die Brücke aktiv (kein eigener Schalter,
kein Neustart nötig):

| Was passiert | Was LernTausch tut |
|--------------|---------------------|
| Das Kind fordert in ChoreOps eine Belohnung an (der Status des Paar-Sensors springt auf **requested**) | Das Kind bekommt in LernTausch die **Aufgabe des Privilegs** — die gleiche, die auch sonst zu diesem Privileg gehört. Läuft schon eine, gibt es keine zweite. |
| Du **bestätigst** die richtige Antwort | LernTausch ruft `choreops.approve_reward` auf: die Punkte werden in ChoreOps abgezogen. Danach läuft die Entitäts-Aktion (Schritt 5). |
| Du **lehnst ab** oder die Aufgabe **läuft ab** | LernTausch ruft `choreops.disapprove_reward` auf — die Belohnung bleibt in ChoreOps offen. |
| Eine richtige, freigegebene Aufgabe **ohne** Belohnung | Gibt es einen **Bonus** in der Zuordnung, ruft LernTausch `choreops.apply_bonus` auf. |

**Was, wenn ChoreOps nicht antwortet?** Deine Freigabe in LernTausch bleibt
immer bestehen — eine kaputte ChoreOps-Instanz nimmt dir nichts weg. Du
bekommst stattdessen einen **Reparatur-Hinweis** (`choreops_link_broken`):
Ein Name wurde in ChoreOps umbenannt, eine Belohnung gelöscht oder ChoreOps
wurde deinstalliert. Prüfe dann die Zuordnung (Schritt 10).

> **Der Genehmiger:** Der ChoreOps-Aufruf trägt dein Home-Assistant-Konto mit —
> ChoreOps prüft selbst, ob du bestätigen darfst. Als Name für ChoreOps'
> Protokoll und Benachrichtigungen verwendet LernTausch den Namen dieses Kontos;
> eine Entscheidung ohne Konto (etwa der Ablauf einer Aufgabe) heißt dort
> „LernTausch". Ein fester Genehmiger wird nicht mehr eingetragen.

---

## 12. Mehr

- [Beispiel-Dashboards und Beispiel-Aufgaben](beispiele/README.md)
- [Projektstatus und Roadmap](STATUS.md)
- [Home Assistant Marketplace / Installation](marketplace.md)
- [WebSocket-API (für Automationen)](ws_api.md)

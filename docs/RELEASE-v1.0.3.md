# Release v1.0.3 -- Ein Scan durch die Logik und die Karten

## Was sich ändert

Ein weiterer Durchgang durch die Logik und das Frontend hat sieben Fehler
gefunden. Alle fielen nur in bestimmten Momenten auf -- deshalb sind sie lange
unbemerkt geblieben.

### 1. Die Klassenstufe zählte sich zwischen Januar und August herunter

Seit v0.27.0 zählt die Klassenstufe eines Kindes sich selbst hoch: einmal pro
Schuljahr, der Schuljahresbeginn ist der 1. September. Verankert ist sie an dem
Schuljahr, in dem sie eingestellt wurde.

Die Prüfung dieses Ankers sah bisher nur nach dem **Kalenderjahr** und nicht
nach dem **laufenden Schuljahr**. Zwischen Januar und August läuft aber das
Schuljahr, das im Vorjahr begonnen hat: Am 15. März 2026 ist das Schuljahr
2025/26, nicht 2026/27. Ein Anker auf 2026 benannte also ein Schuljahr, das
noch gar nicht begonnen hatte -- und die Klassenstufe wurde dadurch um **eine
Stufe nach unten** gezählt, statt nach oben.

Jetzt gilt: Ein Anker muss ein Schuljahr benennen, das **bereits begonnen**
hat. Zwischen Januar und August ist das das Schuljahr des Vorjahres. Der
Fehler ist damit nicht mehr möglich, und ein Anker, der ihn auslöst, wird mit
einer klaren Meldung abgelehnt statt stillschweigend zu wirken.

### 2. Eine Belohnung wurde im selben Moment wieder zurückgenommen

Wer eine Belohnung einrichtet, kann eine **Gegenaktion** angeben: die Aktion,
die läuft, wenn die Aufgabe abgelehnt oder abgelaufen ist (etwa „wieder
ausschalten").

Zwei Fehler an der Zählung der Gegenaktion sind behoben:

* **Die Gegenaktion lief zweimal.** Kamen im selben Übergang eine Ablehnung
  und ein Ablauf zusammen -- zwei Aufgaben derselben Regel --, lief die
  Gegenaktion zweimal. Jetzt läuft sie **einmal** je Privileg.
* **Die Gegenaktion nahm die Belohnung zurück, die gerade verdient wurde.**
  Löste ein Kind eine Aufgabe und lief im selben Übergang die Frist einer
  zweiten Aufgabe derselben Regel ab, lief zuerst die Belohnung und sofort
  danach die Gegenaktion: Das Licht ging an und im gleichen Moment wieder aus.
  Eine Belohnung, die der Übergang selbst verdient, bleibt jetzt stehen.

### 3. Der Anker der Klassenstufe stand im gespeicherten Dokument

Der Anker gehört zur Konfiguration des Kindes -- er steht in den
Kindereinstellungen. Das gespeicherte Dokument führte zusätzlich eine eigene
Kopie, die nirgends gelesen wurde und beim Laden nur zusätzliche Arbeit
machte. Die Kopie ist weg; das gespeicherte Dokument führt jetzt nur noch die
Laufzeitdaten des Kindes, die Klasse von heute eingeschlossen.

### 4. Die Tile-Karte zeigte „Versuch 0/3"

Das Karten-Feature (die Kachel mit dem Fortschritt eines Kindes) zeigte die
**bereits verbrauchten** Versuche, die Kindkarte den **aktuellen**. Für eine
frische Aufgabe stand dort deshalb „Versuch 0/3" und auf der Kindkarte
„Versuch 1/3". Beide zeigen jetzt denselben Versuch: den, in dem das Kind
gerade ist.

### 5. Der Export landete manchmal nirgends

Beim Export der Aufgaben (JSON/CSV) wurde die Adresse der Datei im selben
Moment wieder freigegeben, in dem der Klick den Download ausgelöst hatte. Der
Download läuft aber asynchron -- in Firefox brach er dadurch ab, während das
Panel „Gespeichert als lerntausch-aufgaben.json" meldete. Der Link liegt jetzt
während des Klicks im Dokument, und die Adresse wird danach freigegeben.

### 6. Eine unlesbare Datei blieb stumm

Lies sich eine beim Import ausgewählte Datei nicht (sie wurde wegverschoben,
ein Fehler im Lesen), blieb der Importbereich leer und zeigte keinen Hinweis --
im Browser stand nur eine unbehandelte Zusage in der Konsole. Der Bereich
nennt den Fehler jetzt.

### 7. Die Belohnungsliste trug den Klassennamen der Aufgabensätze

Das Panel zeichnet den Block der Aufgabensätze allein neu und findet ihn über
seinen Klassennamen. Die Belohnungsliste trug denselben Namen -- ein Schreibvorgang
im Aufgabenbereich, der nach dem Wechsel auf die Belohnungsseite noch
nachlief, konnte deshalb die Belohnungsliste mit dem Aufgabensatz-Tabelle
überschreiben. Die beiden Blöcke haben jetzt eigene Namen.

## Was sich nicht ändert

Keine Befehle, Datenformate, Karten oder Rechte ändern sich. Bestehende
Einträge, Karten und Automationen bleiben unverändert gültig. Die
Konfigurationsformate (JSON und CSV) tragen die Klassenstufe und ihren Anker
weiterhin -- nur der **interne** Speicher des Eintrags ist schlanker geworden.
Ein Anker, der ein noch nicht begonnenes Schuljahr nennt, wird abgelehnt: Das
kann nur ein handgeschriebener oder von Hand geänderter Wert sein; die
Einstellungen selbst schreiben immer das laufende Schuljahr.

## Update

Update über den Marketplace, Home Assistant neu starten und den Browser neu
laden. **v1.0.3** muss oben neben „LernTausch" im Panel stehen.

## Getestet

- `pytest`, `ruff`, `mypy --strict`, `scripts/check_version.py` und
  `cd frontend && npm run check && npm test && npm run build` – alles grün.
- Neue Regressionstests: der Anker eines noch nicht begonnenen Schuljahrs
  (Logik und Konfiguration), die Gegenaktion einer Belohnung (Logik und
  Ausführung), das gespeicherte Dokument ohne Anker, der Versuch auf der
  Kachel, der Download des Exports und der Klassenname der Belohnungsliste.

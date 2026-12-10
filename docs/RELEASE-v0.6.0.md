# LernTausch v0.6.0

Die Eltern bekommen ihre eigene Oberfläche: die wartenden Antworten stehen
jetzt auf der Karte, die Konfiguration hat eine Übersichtsseite, und sie
lässt sich als Dokument exportieren und wieder importieren. Dazu die
Ablösung von KidsChores, die Versions-Leitplanke für ChoreOps und der
Aufgaben-Pool, der zwei Geschwister nie mehr dieselbe Rechnung gibt.

**Warum 0.6.0 und nicht 0.5.1:** für die Nutzer kommen drei neue Flächen
dazu — die Freigaben auf der Karte, das Config-Panel und der Export/Import
der Konfiguration. Am Draht-Format ändert sich genau eine Stelle: das
**Dokument der Eltern** bekommt den Schlüssel `pending_approvals` (die
wartenden Antworten, je Kind gruppiert). Das **gespeicherte Zustandsdokument**
ändert seine Form **nicht** — alte Dokumente laden unverändert weiter, ein
gespeicherter Eintrag muss nicht neu angelegt werden. Das ist eine
Minor-Version.

## Neu

- **AP21 — das Config-Panel unter den Einstellungen.** Unter
  *Einstellungen → Geräte & Dienste → LernTausch* gibt es jetzt eine eigene
  Seite: **Kinder, Aufgaben und Regeln auf einen Blick**. Sie ist **nur
  lesend** — geändert wird weiterhin über die Formulare der Untereinträge,
  damit die beiden Editoren nicht auseinanderlaufen. Die Daten kommen über
  denselben rechtegefilterten Weg wie die Karte; ein Kind sieht dort nichts.
- **AP22 — die Konfiguration exportieren und importieren.** Zwei neue
  eltern-only Aktionen: `lerntausch_export_config` liefert die Konfiguration
  des Eintrags als **Dokument** (JSON oder CSV), `lerntausch_import_config`
  liest ein solches Dokument wieder ein. Das Dokument trägt die Kinder, die
  Aufgaben und die Regeln — **nicht** den Fortschritt der Kinder, **nicht**
  die Klassenstufe (die folgt aus dem Geburtsjahr) und **nicht** die
  Eltern-, Prämien- und ChoreOps-Einträge. Ein Import **mischt**: er legt
  An, aktualisiert Vorhandenes und löscht nichts.
- **AP62 — die wartenden Antworten auf der Karte.** Das Dokument der Eltern
  trägt jetzt `pending_approvals`: je wartender Antwort die Challenge, das
  Kind, die Frage, die gegebene Antwort, die Versuche und der Zeitpunkt. Die
  Karte listet sie **je Kind gruppiert** und bietet je Antwort **Freigeben**
  und **Ablehnen** (44-px-Knöpfe, das Ergebnis wird über `role="status"`
  vorgelesen). Das Dokument eines Kindes trägt die Liste **nie**. Der
  Schalter `show_approvals` ist **aus** (Vorgabe).
- **AP77 — die KidsChores-Ablösung und die Versions-Leitplanke.** LernTausch
  spricht nur noch mit **ChoreOps**. Ist noch ein **KidsChores**-Eintrag
  geladen, meldet LernTausch den Hinweis `kidschores_detected`; ist das
  installierte ChoreOps älter als **1.6.0**, meldet es
  `choreops_version_unsupported`. Beides sind **Hinweise**, keine Fehler: der
  Eintrag lädt weiter, und die Version wird aus dem **Manifest der
  installierten Integration** gelesen und **nach Zahlen** verglichen.
- **AP78 — je Klasse ein Aufgaben-Batch.** Die Fragen einer Klasse werden
  jetzt **einmal** gezogen und paarweise verschieden verteilt: zwei Kinder
  derselben Klasse bekommen nie dieselbe Rechnung. Vorher bekam in **14 von
  2000** Seeds das zweite Kind **gar keine** Aufgabe (der seltene Flake
  „child produced no new challenge"); jetzt sind es **0 von 2000**.

## Behoben

- **Zwei Geschwister konnten dieselbe Rechnung bekommen** (AP78). Die
  Zuteilung zog **je Kind** ein eigenes Batch, und ein Batch garantiert nur
  *innerhalb* sich verschiedene Fragen — zwei Batches derselben Klasse
  konnten dieselbe Frage enthalten. Das "used"-Set übersprang dann die
  Dublette, und das zweite Kind der Klasse bekam **nichts**: kein falsches
  Ergebnis, sondern eine leere Hand. Gemessen über 2000 Seeds: **14 von 2000
  Kindern ohne Aufgabe → 0 von 2000**. Die Kapazität der Klasse wird jetzt
  ehrlich gemeldet, statt den Rohfehler des Generators durchzulassen.
- **Der Build-Banner nannte einen veralteten Cache-Handle.** Der Banner des
  Frontend-Moduls fest codierte `?v=0.3.2`, während die Version 0.5.0 war. Die
  Query, die die Integration registriert (`const.FRONTEND_VERSION`), **ist**
  der Cache-Handle — der Banner musste also die **aktuelle** Version nennen.
  Er sagt jetzt `?v=0.6.0`.

## Technisch

- **Die ChoreOps-Version kommt aus dem Manifest** der installierten
  Integration — gelesen über core's Loader
  (`homeassistant.loader.async_get_integration`), also über den Weg, den die
  Home-Assistant-Oberfläche selbst geht. **Nicht** aus `ConfigEntry.version`:
  das ist in core eine `int` und die **Schema-Version des Eintrags**, nicht
  das Release der Integration, die ihn angelegt hat; ein Guard, der sie
  läse, würde in einem echten Home Assistant nie auslösen. Der Vergleich
  läuft **nach Zahlen** (`1.10.0` ist neuer als `1.6.0`; als Text wäre es
  umgekehrt), und eine nicht lesbare Version wird **gemeldet**, nie geraten.
  Die Leitplanke 1.6.0 ist eine **Politik** („das Release, gegen das die
  Brücke gebaut und geprüft ist"): ChoreOps 1.5.2 bietet `approve_reward`,
  `disapprove_reward`, `apply_bonus` und denselben Reward-Sensor schon, die
  öffentliche Oberfläche kann 1.5.2 also nicht von 1.6.0 unterscheiden.
- **KidsChores wird nicht mehr angebundet.** LernTausch ruft die alte Domain
  nicht auf, liest ihren Speicher nicht und entlädt sie nicht; der Weg
  heraus ist die Migration, die ChoreOps beim Einrichten selbst mitbringt.
- **Der neue Schlüssel `pending_approvals`** steht nur im Dokument der
  **Eltern** (`ws_parent_view.py`). Die Datensätze sind **Whitelists** — ein
  frisches Mapping aus einer festen Feldliste —, die Optionen einer
  Multiple-Choice-Aufgabe reisen **ohne** den Schlüssel, der die richtige
  nennt. Das Kind-Dokument trägt den Schlüssel nicht, auch nicht für die
  eigene wartende Antwort; dort ist die Phase `awaiting_approval` die
  Tatsache.
- **Die zwei neuen Aktionen und ihre Antwortflags.** `lerntausch_export_config`
  ist mit `SupportsResponse.ONLY` registriert (nur lesend: das Dokument *ist*
  das Ergebnis, der Aufrufer muss die Antwort verlangen),
  `lerntausch_import_config` mit `SupportsResponse.OPTIONAL` (es schreibt und
  antwortet zusätzlich mit einer Zusammenfassung). Das Dokument ist ein
  **JSON-Objekt** — core liefert eine Service-Antwort nur als eines.
- **Das Config-Panel** ist mit
  `homeassistant.components.panel_custom.async_register_panel` und
  `config_panel_domain=DOMAIN` registriert (das ist es, was die Seite aus dem
  Config-Eintrag öffnet), `require_admin=True`, und wieder abgebaut, wenn der
  Eintrag entladen wird. Es trägt **keinen** Manifest-Eintrag für
  `panel_custom`: eine deklarierte Abhängigkeit ist eine **Voraussetzung** —
  core ließe die Integration scheitern, wenn sie nicht hochkommt — und das
  Panel ist keine Voraussetzung. Fehlt `panel_custom` oder das
  Frontend-Modul, wird das gemeldet und der Eintrag richtet sich trotzdem ein.
  **Ein Panel je Lauf**: der URL-Pfad ist eindeutig (core's Index-View kennt
  nur das *erste* Segment eines Pfads), also registriert nur der erste
  Eintrag eines Laufs das Panel.
- **Die Kompatibilität:** das **gespeicherte Zustandsdokument** ändert seine
  Form nicht — `STORAGE_VERSION` bleibt 1, und die neuen Felder sind
  additive. Ein Dokument, das vor diesem Release geschrieben wurde, lädt
  unverändert weiter. Neu ist nur der **Schlüssel im WebSocket-Dokument der
  Eltern** (`pending_approvals`), und der betrifft nur die Anzeige.

## Installation

Über den **Home Assistant Marketplace** (Home Assistant 2026.11 oder neuer):
*Einstellungen → Marketplace → Von Link hinzufügen* und
`icem0/lerntausch` (oder die vollständige Repository-URL) eingeben, dann auf
der LernTausch-Seite **Installieren**. Die Integration öffnet danach ihren
Einrichtungsdialog — ohne Neustart. Die Karte ist im Paket enthalten und
registriert sich selbst, sobald die Integration eingerichtet ist. HACS
-installierte Bestände migrieren mit dem Marketplace-Update.

**Full Changelog**: https://github.com/icem0/lerntausch/compare/v0.5.0...v0.6.0
